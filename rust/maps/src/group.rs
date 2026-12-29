//! Groups of objects that are placed together or not at all.
use crate::class::TileClass;
use crate::constraint::Constraint;
use crate::map::{Object, RandomMap};
use crate::terrain::Name;
use crate::vector::{Number, Vec2, vec2};
use std::f64::consts::PI;

/// A number of equal things near the center of a group.
#[derive(Clone)]
pub struct Item {
    /// One of these is chosen every time.
    templates: Vec<Name>,
    count: (f64, f64),
    distance: (f64, f64),
    angle: (f64, f64),
    apart: f64,
}

/// Between `min` and `max` things at `nearest` to `farthest` tiles from the center of the group.
pub fn item(template: Name, min: impl Number, max: impl Number, nearest: impl Number, farthest: impl Number) -> Item {
    any_item(&[template], min, max, nearest, farthest)
}

/// Like `item` with one of several templates for the whole group.
pub fn any_item(templates: &[Name], min: impl Number, max: impl Number, nearest: impl Number, farthest: impl Number) -> Item {
    Item {
        templates: templates.into(),
        count: (min.number(), max.number()),
        distance: (nearest.number(), farthest.number()),
        angle: (0.0, 2.0 * PI),
        apart: 1.0,
    }
}

impl Item {
    /// Things are turned to an angle in this range.
    pub fn turned(self, min: impl Number, max: impl Number) -> Self {
        Self {
            angle: (min.number(), max.number()),
            ..self
        }
    }

    /// Smallest distance to all other things of the group, one tile unless something else is said.
    pub fn apart(self, distance: impl Number) -> Self {
        Self {
            apart: distance.number(),
            ..self
        }
    }

    /// Finds places for all things around the center. `taken` are places with the distance to keep from them.
    fn places(
        &self,
        map: &RandomMap,
        center: Vec2,
        taken: Option<&[(Vec2, f64)]>,
        constraint: &Constraint,
    ) -> Option<Vec<(Name, Vec2, f64)>> {
        const RETRIES: usize = 30;
        // A choice of one needs no random number.
        let template = if let [only] = self.templates[..] {
            only
        } else {
            *map.random.pick(&self.templates)
        };
        let border = |at| {
            if template.starts_with("actor|") {
                map.is_inside(at, 0)
            } else {
                map.is_passable(at)
            }
        };
        let mut found: Vec<(Name, Vec2, f64)> = Vec::new();
        let mut failed = 0;
        // The number is rolled again with every thing, which makes high numbers rare.
        while (found.len() as f64) < map.random.whole(self.count.0, self.count.1) {
            loop {
                let distance = map.random.float(self.distance.0, self.distance.1);
                let at = center + vec2(0.5, 0.5) + vec2(distance, 0).rotate(-map.random.angle());
                let free = |place: Vec2, apart: f64| place.distance_to_squared(at) >= apart * apart;
                let has_room = |taken: &[(Vec2, f64)]| {
                    found.iter().all(|(_, place, _)| free(*place, self.apart))
                        && taken.iter().all(|(place, apart)| free(*place, apart.max(self.apart)))
                };
                if border(at) && taken.is_none_or(has_room) && constraint.allows(map, at.floor()) {
                    found.push((template, at, map.random.float(self.angle.0, self.angle.1)));
                    break;
                }
                if failed > RETRIES {
                    return None;
                }
                failed += 1;
            }
        }
        Some(found)
    }
}

/// Things that are placed together.
#[derive(Clone)]
pub struct Group {
    items: Vec<Item>,
    overlapping: bool,
    class: Option<TileClass>,
    player: usize,
}

/// Things of nature that keep their distance to each other.
pub fn group(items: impl Into<Vec<Item>>) -> Group {
    Group {
        items: items.into(),
        overlapping: false,
        class: None,
        player: 0,
    }
}

impl Group {
    /// Things may stand in each other.
    pub fn overlapping(self) -> Self {
        Self { overlapping: true, ..self }
    }

    /// Adds the tiles with things to a class.
    pub fn marking(self, class: impl Into<Option<TileClass>>) -> Self {
        Self {
            class: class.into(),
            ..self
        }
    }

    pub fn owned_by(self, player: usize) -> Self {
        Self { player, ..self }
    }

    /// Place everything around a center or nothing at all.
    pub fn place(&self, map: &RandomMap, center: Vec2, constraint: &Constraint) -> Option<Vec<Object>> {
        let center = center.round();
        let mut places = Vec::new();
        let mut taken = Vec::new();
        for item in &self.items {
            let found = item.places(map, center, (!self.overlapping).then_some(&taken), constraint)?;
            taken.extend(found.iter().map(|(_, place, _)| (*place, item.apart)));
            places.extend(found);
        }
        let place = |(template, at, angle): (Name, Vec2, f64)| {
            if let Some(class) = self.class {
                map.mark(class, at.floor());
            }
            map.place_anywhere(template, self.player, at, angle)
        };
        Some(places.into_iter().map(place).collect())
    }
}
