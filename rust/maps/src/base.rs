//! The first buildings, units and resources of every player.
use crate::avoid;
use crate::class::TileClass;
use crate::constraint::{ANYWHERE, Constraint};
use crate::group::{Group, Item, group, item};
use crate::map::RandomMap;
use crate::painter::{Painter, layered, mark};
use crate::placer::{CenteredPlacer, Everywhere, Placer, clump, disk};
use crate::players::Placement;
use crate::terrain::{Name, Terrain, name};
use crate::vector::{Number, Vec2, around, disk_area, round, times, vec2};
use std::f64::consts::PI;

/// Direction in which buildings look.
pub const BUILDING_ANGLE: f64 = -1.0 / 4.0 * PI;

const CHICKEN: Name = "gaia/fauna_chicken";

/// What a people begins with if it needs protection right from the start.
#[derive(Clone, Copy, PartialEq)]
pub enum Defence {
    None,
    Towers,
    Walls,
}

/// Paved ground around the civic centre.
pub struct City {
    /// Terrain at the border and in the middle.
    pub terrains: Option<[Terrain; 2]>,
    /// Width of the outer terrain.
    pub border: f64,
    /// A third of the usual size of a base unless something else is said.
    pub radius: Option<f64>,
    pub coherence: f64,
    pub smoothness: f64,
    pub painter: Box<dyn Painter>,
}

impl City {
    pub fn new(outer: impl Into<Terrain>, inner: impl Into<Terrain>) -> Self {
        Self {
            terrains: Some([outer.into(), inner.into()]),
            ..Self::painted(())
        }
    }

    /// Ground that is made by the painter alone.
    pub fn painted(painter: impl Painter + 'static) -> Self {
        Self {
            terrains: None,
            border: 1.0,
            radius: None,
            coherence: 0.6,
            smoothness: 0.3,
            painter: Box::new(painter),
        }
    }

    /// Paints something else as well.
    pub fn with(self, painter: impl Painter + 'static) -> Self {
        Self {
            painter: Box::new(painter),
            ..self
        }
    }
}

pub struct Animals {
    pub template: Name,
    /// Groups of animals.
    pub groups: usize,
    /// Smallest and largest number in every group. Without it there is as much food as with five chicken.
    pub count: Option<(f64, f64)>,
    /// Distance from the civic centre.
    pub distance: f64,
    /// Distance from the center of the group.
    pub spread: (f64, f64),
}

impl Animals {
    pub fn new(template: Name) -> Self {
        Self {
            template,
            groups: 2,
            count: None,
            distance: 9.0,
            spread: (0.0, 2.0),
        }
    }

    pub fn chicken() -> Self {
        Self::new(CHICKEN)
    }
}

pub struct Berries {
    pub template: Name,
    pub count: (f64, f64),
    pub distance: f64,
    pub spread: (f64, f64),
}

impl Berries {
    pub fn new(template: Name) -> Self {
        Self {
            template,
            count: (5.0, 5.0),
            distance: 12.0,
            spread: (1.0, 3.0),
        }
    }
}

pub enum BaseMine {
    One(Name),
    /// Many small ones with their own ground.
    Formation(Name, Terrain),
}

impl From<Name> for BaseMine {
    fn from(template: Name) -> Self {
        Self::One(template)
    }
}

pub struct Mines {
    pub mines: Vec<BaseMine>,
    pub distance: f64,
    /// Smallest and largest angle between two mines.
    pub angle: (f64, f64),
    /// What stands around every mine.
    pub around: Vec<Item>,
}

impl Mines {
    pub fn new<const N: usize>(mines: [impl Into<BaseMine>; N]) -> Self {
        let mines = mines.into_iter().map(Into::into).collect();
        Self {
            mines,
            distance: 12.0,
            angle: (PI / 6.0, PI / 3.0),
            around: Vec::new(),
        }
    }
}

pub struct Trees {
    pub template: Name,
    pub count: Option<f64>,
    pub distance: (f64, f64),
    pub spread: (f64, f64),
}

impl Trees {
    pub fn new(template: Name, count: impl Number) -> Self {
        Self {
            count: Some(count.number()),
            ..Self::usual(template)
        }
    }

    /// The usual number of trees for the size of the map.
    pub fn usual(template: Name) -> Self {
        Self {
            template,
            count: None,
            distance: (11.0, 13.0),
            spread: (0.0, 5.0),
        }
    }
}

pub struct Decoration {
    pub template: Name,
    pub distance: (f64, f64),
}

impl Decoration {
    pub fn new(template: Name) -> Self {
        Self {
            template,
            distance: (8.0, 11.0),
        }
    }
}

/// Everything that belongs to a base next to the civic centre and the first units.
pub struct Base {
    /// Class for the ground of the civic centre.
    pub class: Option<TileClass>,
    /// Class for the resources, which keep away from each other.
    pub resource_class: TileClass,
    /// Where resources may be.
    pub constraint: Constraint,
    pub defence: Defence,
    pub city: Option<City>,
    pub trees: Option<Trees>,
    pub mines: Option<Mines>,
    /// Templates of treasures and how many of them there are.
    pub treasures: Vec<(Name, f64)>,
    pub berries: Option<Berries>,
    pub animals: Option<Animals>,
    pub decoration: Option<Decoration>,
}

impl Base {
    /// A base without any resources.
    pub fn new(class: TileClass, resource_class: TileClass) -> Self {
        Self {
            class: Some(class),
            resource_class,
            constraint: ANYWHERE,
            defence: Defence::Walls,
            city: None,
            trees: None,
            mines: None,
            treasures: Vec::new(),
            berries: None,
            animals: None,
            decoration: None,
        }
    }
}

/// Things that are placed around a base.
struct Surroundings<'a> {
    map: &'a RandomMap<'a>,
    center: Vec2,
    class: TileClass,
    constraint: Constraint,
}

impl Surroundings<'_> {
    /// Places a group at any angle within some tries.
    fn place(&self, group: &Group, distance: impl Fn() -> f64) -> bool {
        (0..30).any(|_| {
            let distance = distance();
            let place = vec2(0, distance).rotate(self.map.random.angle()) + self.center;
            self.map.place_group(group, place, &self.constraint).is_some()
        })
    }

    fn place_trees(&self, trees: &Trees) {
        let count = trees.count.unwrap_or_else(|| self.map.scale(7, 20)).floor();
        let trees_here = group([item(trees.template, count, count, trees.spread.0, trees.spread.1)])
            .overlapping()
            .marking(self.class);
        self.place(&trees_here, || self.map.random.float(trees.distance.0, trees.distance.1));
    }

    fn place_mines(&self, mines: &Mines) {
        let map = self.map;
        let step = map.random.float(mines.angle.0, mines.angle.1);
        let middle = (mines.mines.len() as f64 - 1.0) / 2.0;
        for _ in 0..75 {
            let start = map.random.angle();
            let place = |i: usize| (vec2(0, mines.distance).rotate(start + step * (i as f64 + middle)) + self.center).round();
            let usable = |place: Vec2| map.is_passable(place) && self.constraint.allows(map, place);
            let places: Option<Vec<Vec2>> = (0..mines.mines.len()).map(|i| Some(place(i)).filter(|p| usable(*p))).collect();
            let Some(places) = places else { continue };
            for (mine, place) in mines.mines.iter().zip(places) {
                match mine {
                    BaseMine::One(template) => {
                        let mut items = vec![item(template, 1, 1, 0, 0)];
                        items.extend(mines.around.iter().cloned());
                        map.place_group(&group(items).marking(self.class), place, ANYWHERE);
                    }
                    BaseMine::Formation(template, terrain) => {
                        map.create_mine_formation(place, template, *terrain);
                        map.mark(self.class, place);
                    }
                }
            }
            return;
        }
    }

    fn place_treasures(&self, treasures: &[(Name, f64)]) {
        for (template, count) in treasures {
            let treasure = group([item(template, *count, *count, 1, 3)]).overlapping().marking(self.class);
            if !self.place(&treasure, || self.map.random.float(11, 13)) {
                return;
            }
        }
    }

    fn place_berries(&self, berries: &Berries) {
        let bushes = item(
            berries.template, berries.count.0, berries.count.1, berries.spread.0, berries.spread.1,
        );
        self.place(&group([bushes]).marking(self.class), || berries.distance);
    }

    fn place_animals(&self, animals: &Animals) {
        let food = |template: Name| self.map.template_number(template, "ResourceSupply/Max");
        let usual = || {
            if animals.template == CHICKEN {
                5.0
            } else {
                round(5.0 * (food(CHICKEN) / food(animals.template)))
            }
        };
        let (min, max) = animals.count.unwrap_or_else(|| (usual(), usual()));
        let animals_here = group([item(animals.template, min, max, animals.spread.0, animals.spread.1)]).marking(self.class);
        for _ in 0..animals.groups {
            if !self.place(&animals_here, || animals.distance) {
                return;
            }
        }
    }

    fn place_decoration(&self, decoration: &Decoration) {
        let things = group([item(decoration.template, 2, 5, 0, 1)]).overlapping().marking(self.class);
        for _ in times(self.map.scale(2, 5)) {
            if !self.place(&things, || self.map.random.whole(decoration.distance.0, decoration.distance.1)) {
                return;
            }
        }
    }
}

impl RandomMap<'_> {
    /// Usual radius of a base.
    pub fn base_radius(&self) -> f64 {
        self.scale(15, 25)
    }

    /// Bases for all players, unless they have to find their own place.
    pub fn place_bases(&self, players: &Placement, base: &Base) {
        self.log("Creating playerbases");
        for (player, position) in players.ids.iter().zip(&players.positions) {
            self.place_base(*player, *position, base);
        }
    }

    pub fn place_base(&self, player: usize, position: Vec2, base: &Base) {
        if self.settings.nomad {
            return;
        }
        self.place_starting_entities(position, player, base.defence);
        if let Some(class) = base.class {
            self.mark_civic_centre(position, class);
        }
        if let Some(city) = &base.city {
            self.create_area(
                clump(
                    disk_area(city.radius.unwrap_or(self.base_radius() / 3.0)).floor(),
                    city.coherence,
                    city.smoothness,
                    f64::INFINITY,
                )
                .at(position),
                (city.terrains.map(|t| layered(t, &[city.border])), &city.painter),
                ANYWHERE,
            );
        }
        let constraint = avoid![base.resource_class, 4] & base.constraint.clone();
        let surroundings = self.around_base(position, base.resource_class, constraint);
        base.trees.iter().for_each(|t| surroundings.place_trees(t));
        base.mines.iter().for_each(|m| surroundings.place_mines(m));
        surroundings.place_treasures(&base.treasures);
        base.berries.iter().for_each(|b| surroundings.place_berries(b));
        base.animals.iter().for_each(|a| surroundings.place_animals(a));
        base.decoration.iter().for_each(|d| surroundings.place_decoration(d));
    }

    fn around_base(&self, center: Vec2, class: TileClass, constraint: Constraint) -> Surroundings<'_> {
        Surroundings {
            map: self,
            center,
            class,
            constraint,
        }
    }

    // Single parts of a base for maps that need another order

    pub fn place_base_berries(&self, position: Vec2, berries: &Berries, class: TileClass) {
        self.around_base(position, class, ANYWHERE).place_berries(berries);
    }

    pub fn place_base_animals(&self, position: Vec2, animals: &Animals, class: TileClass) {
        self.around_base(position, class, ANYWHERE).place_animals(animals);
    }

    pub fn place_base_treasures(&self, position: Vec2, treasures: &[(Name, f64)], class: TileClass) {
        self.around_base(position, class, ANYWHERE).place_treasures(treasures);
    }

    pub fn place_base_decoration(&self, position: Vec2, decoration: &Decoration, class: TileClass) {
        self.around_base(position, class, ANYWHERE).place_decoration(decoration);
    }

    /// Keeps other things off the civic centre.
    pub fn mark_civic_centre(&self, position: Vec2, class: TileClass) {
        self.create_area(disk(5).at(position), mark(class), ANYWHERE);
    }

    /// Civic centre and first units of a player, with walls if the people has them from the start and there is enough room.
    pub fn place_starting_entities(&self, position: Vec2, player: usize, defence: Defence) {
        self.place_entities(position, player, &self.starting_entities(player), 6);
        if self.civ(player) != "iber" || self.size() <= 128.0 {
            return;
        }
        let style = self.stone_walls(player);
        let walls = self.walls(&style).owned_by(player);
        match defence {
            Defence::None => {}
            Defence::Towers => drop(walls.polygon(position, 15, &["entry"], BUILDING_ANGLE, 7)),
            Defence::Walls => drop(walls.circuit(position, 20)),
        }
    }

    /// Templates and numbers of what the people of a player begins with.
    pub fn starting_entities(&self, player: usize) -> Vec<(Name, usize)> {
        self.civs[self.civ(player)].start.clone()
    }

    /// Place a building with units around it, or only units.
    pub fn place_entities(&self, position: Vec2, player: usize, entities: &[(Name, usize)], distance: impl Number) {
        const SPACE: f64 = 2.0;
        for (i, (template, count)) in entities.iter().enumerate() {
            if i == 0 && template.starts_with("structures/") {
                self.place(template, player, position, BUILDING_ANGLE);
                continue;
            }
            let angle = BUILDING_ANGLE - PI * (1.0 - i as f64 / 2.0);
            for n in 0..*count {
                let aside = vec2(SPACE * (-(n as f64) + (*count as f64 - 1.0) / 2.0), 0);
                self.place(template, player, around(position, distance, angle) + aside.rotate(angle), angle);
            }
        }
    }

    /// Without fixed bases: the first units of every player anywhere, with treasures if they cannot pay for a civic centre.
    pub fn place_nomads(&self, class: TileClass, constraint: impl Into<Constraint>) -> Option<Placement> {
        if !self.settings.nomad {
            return None;
        }
        self.log("Placing nomad starting units");
        let constraint = constraint.into().remembered(self);
        let mut placement = Placement {
            ids: self.random.shuffled(&self.players()),
            ..Placement::default()
        };
        for player in &placement.ids {
            let units = group(self.nomad_items(*player)).marking(class).owned_by(*player);
            let place = [1.0, 1.0 / 2.0, 1.0 / 4.0, 0.0].into_iter().find_map(|share| {
                let constraint = constraint.clone() & avoid![class, self.scale(60, 240) * share];
                (0..=200).find_map(|_| {
                    let place = self.random_place(true);
                    self.place_group(&units, place, &constraint).map(|_| place)
                })
            });
            // Random places may all have been bad ones: is there any at all?
            let place = place.or_else(|| {
                let tiles = self.random.shuffled(&Everywhere.place(self, &constraint).unwrap_or_default());
                tiles
                    .into_iter()
                    .find(|place| self.place_group(&units, *place, &constraint).is_some())
            });
            match place {
                Some(place) => placement.positions.push(place),
                None => self.fail(format!("there is no room for player {player}")),
            }
        }
        Some(placement)
    }

    fn nomad_items(&self, player: usize) -> Vec<Item> {
        let units = self
            .starting_entities(player)
            .into_iter()
            .filter(|(template, _)| template.starts_with("units/"));
        let units = units.map(|(template, count)| item(template, count, count, 1, 3));
        let civic_centre = self.template(&format!("structures/{}/civil_centre", self.civ(player)));
        let costs = civic_centre.get("Cost/Resources").map(|r| r.children.clone()).unwrap_or_default();
        let treasures = costs.into_iter().map(|(resource, cost)| {
            let template = name(&format!(
                "gaia/treasure/{}",
                if resource == "food" { "food_jars" } else { &resource }
            ));
            let missing = cost.text.trim().parse::<f64>().unwrap_or(0.0) - self.settings.starting_resources;
            let count = (missing / self.template_number(template, &format!("Treasure/Resources/{resource}")))
                .ceil()
                .max(0.0);
            item(template, count, count, 3, 5)
        });
        units.chain(treasures).collect()
    }
}
