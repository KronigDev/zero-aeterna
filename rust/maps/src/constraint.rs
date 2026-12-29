//! Conditions that a tile has to meet.
use crate::area::Area;
use crate::class::TileClass;
use crate::map::RandomMap;
use crate::mask::Mask;
use crate::terrain::Name;
use crate::vector::{Number, Vec2};
use std::cell::Cell;
use std::ops::{BitAnd, BitOr};
use std::rc::Rc;

#[derive(Clone)]
pub enum Constraint {
    Anywhere,
    /// No tile of the class within the distance.
    Avoid(TileClass, f64),
    /// Only tiles of the class within the distance.
    Stay(TileClass, f64),
    /// Some tile of the class within the distance.
    Near(TileClass, f64),
    /// Some tile outside of the class within the first distance and some tile of the class within the second.
    Border(TileClass, f64, f64),
    Height(f64, f64),
    Slope(f64, f64),
    Texture(Name),
    OtherTexture(Name),
    InAreas(Rc<[Area]>),
    OutsideAreas(Rc<[Area]>),
    /// Touches one of the areas from outside.
    NextToAreas(Rc<[Area]>),
    /// Not on the border of the map.
    Passable,
    All(Rc<[Constraint]>),
    Any(Rc<[Constraint]>),
    /// Remembers what was found for every tile: 1 for no and 2 for yes.
    Remembered(Rc<Constraint>, Rc<[Cell<u8>]>),
}

pub const ANYWHERE: Constraint = Constraint::Anywhere;

/// `avoid![class, distance, other, distance]`: keeps the given distances to the classes.
#[macro_export]
macro_rules! avoid {
    ($($class:expr, $distance:expr),+ $(,)?) => {
        $crate::constraint::all([$($crate::constraint::Constraint::Avoid($class, $crate::vector::Number::number($distance))),+])
    };
}

/// `stay![class, distance, other, distance]`: stays inside the classes and away from their borders.
#[macro_export]
macro_rules! stay {
    ($($class:expr, $distance:expr),+ $(,)?) => {
        $crate::constraint::all([$($crate::constraint::Constraint::Stay($class, $crate::vector::Number::number($distance))),+])
    };
}

pub fn all<const N: usize>(constraints: [Constraint; N]) -> Constraint {
    Constraint::All(constraints.into())
}

pub fn near(class: TileClass, distance: impl Number) -> Constraint {
    Constraint::Near(class, distance.number())
}

/// Close to the border of a class: at most `inside` tiles into it and `outside` tiles away from it.
pub fn border(class: TileClass, inside: impl Number, outside: impl Number) -> Constraint {
    Constraint::Border(class, inside.number(), outside.number())
}

pub fn height(min: impl Number, max: impl Number) -> Constraint {
    Constraint::Height(min.number(), max.number())
}

pub fn slope(min: impl Number, max: impl Number) -> Constraint {
    Constraint::Slope(min.number(), max.number())
}

pub fn in_areas(areas: &[Area]) -> Constraint {
    Constraint::InAreas(areas.into())
}

pub fn outside_areas(areas: &[Area]) -> Constraint {
    Constraint::OutsideAreas(areas.into())
}

pub fn next_to_areas(areas: &[Area]) -> Constraint {
    Constraint::NextToAreas(areas.into())
}

/// Every condition has to be met.
impl<C: Into<Constraint>> BitAnd<C> for Constraint {
    type Output = Self;
    fn bitand(self, other: C) -> Self {
        all([self, other.into()])
    }
}

impl<C: Into<Constraint>> BitAnd<C> for &Constraint {
    type Output = Constraint;
    fn bitand(self, other: C) -> Constraint {
        self.clone() & other
    }
}

/// One of the conditions has to be met.
impl<C: Into<Constraint>> BitOr<C> for Constraint {
    type Output = Self;
    fn bitor(self, other: C) -> Self {
        Self::Any([self, other.into()].into())
    }
}

/// Allows to use a constraint several times without cloning it in every script.
impl From<&Constraint> for Constraint {
    fn from(constraint: &Constraint) -> Self {
        constraint.clone()
    }
}

impl Constraint {
    /// Looks at every tile only once, however the map changes later.
    pub fn remembered(self, map: &RandomMap) -> Self {
        Self::Remembered(self.into(), vec![Cell::new(0); map.side() * map.side()].into())
    }

    /// Takes everything out of the mask that is not allowed. That is the same as asking for every single tile, but much faster.
    pub(crate) fn narrow(&self, map: &RandomMap, tiles: &mut Mask) {
        let around = |class: &TileClass, distance: f64, marked: bool| map.classes.borrow()[class.0].mask(marked).grown(distance);
        let inside = |area: &Area| Mask::from_points(map.side(), area.points());
        match self {
            Self::Anywhere => {}
            Self::Avoid(class, distance) => tiles.remove(&around(class, *distance, true)),
            Self::Stay(class, distance) => tiles.remove(&around(class, *distance, false)),
            Self::Near(class, distance) => tiles.keep(&around(class, *distance, true)),
            Self::Border(class, inside, outside) => {
                tiles.keep(&around(class, *outside, true));
                tiles.keep(&around(class, *inside, false));
            }
            Self::OutsideAreas(areas) => areas.iter().for_each(|a| tiles.remove(&inside(a))),
            Self::InAreas(areas) => tiles.keep(&union(map, areas.iter().map(inside))),
            Self::NextToAreas(areas) => {
                const NEIGHBOURS: f64 = 1.5;
                tiles.keep(&union(
                    map,
                    areas.iter().map(inside).map(|area| {
                        let mut border = area.grown(NEIGHBOURS);
                        border.remove(&area);
                        border
                    }),
                ));
            }
            Self::All(constraints) => constraints.iter().for_each(|c| c.narrow(map, tiles)),
            Self::Any(constraints) => {
                let mut found = Mask::empty(map.side());
                for constraint in constraints.iter() {
                    let mut rest = tiles.clone();
                    rest.remove(&found);
                    constraint.narrow(map, &mut rest);
                    found.add(&rest);
                }
                *tiles = found;
            }
            Self::Height(..) | Self::Slope(..) | Self::Texture(_) | Self::OtherTexture(_) | Self::Passable | Self::Remembered(..) => {
                tiles.retain(|at| self.allows(map, at));
            }
        }
    }

    pub fn allows(&self, map: &RandomMap, at: Vec2) -> bool {
        let marks = |class: &TileClass| std::cell::Ref::map(map.classes.borrow(), |classes| &classes[class.0]);
        match self {
            Self::Anywhere => true,
            Self::Avoid(class, distance) => !marks(class).any_marked(at, *distance),
            Self::Stay(class, distance) => !marks(class).any_unmarked(at, *distance),
            Self::Near(class, distance) => marks(class).any_marked(at, *distance),
            Self::Border(class, inside, outside) => marks(class).any_marked(at, *outside) && marks(class).any_unmarked(at, *inside),
            Self::Height(min, max) => (*min..=*max).contains(&map.height(at)),
            Self::Slope(min, max) => (*min..=*max).contains(&map.slope(at)),
            Self::Texture(texture) => map.texture(at) == *texture,
            Self::OtherTexture(texture) => map.texture(at) != *texture,
            Self::InAreas(areas) => areas.iter().any(|a| a.contains(at)),
            Self::OutsideAreas(areas) => !areas.iter().any(|a| a.contains(at)),
            Self::NextToAreas(areas) => areas.iter().any(|a| !a.contains(at) && map.neighbours(at).any(|n| a.contains(n))),
            Self::Passable => map.is_passable(at),
            Self::All(constraints) => constraints.iter().all(|c| c.allows(map, at)),
            Self::Any(constraints) => constraints.iter().any(|c| c.allows(map, at)),
            Self::Remembered(constraint, known) => {
                let known = &known[at.x as usize * map.side() + at.y as usize];
                if known.get() == 0 {
                    known.set(1 + u8::from(constraint.allows(map, at)));
                }
                known.get() == 2
            }
        }
    }
}

fn union(map: &RandomMap, masks: impl Iterator<Item = Mask>) -> Mask {
    masks.fold(Mask::empty(map.side()), |mut all, mask| {
        all.add(&mask);
        all
    })
}
