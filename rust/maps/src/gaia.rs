//! What nature offers: forests, mines, animals and things that are only nice to look at.
use crate::class::TileClass;
use crate::constraint::{ANYWHERE, Constraint};
use crate::create::Amount;
use crate::group::{Item, group, item};
use crate::map::RandomMap;
use crate::painter::{cover, layered, mark};
use crate::placer::{CenteredPlacer, chain, disk};
use crate::terrain::{Name, Terrain};
use crate::vector::{Number, Vec2, around, round, times};
use crate::{avoid, stay, terrains};
use std::f64::consts::PI;

/// Terrains of the two kinds of forests on a map.
#[derive(Clone, Copy)]
pub struct Forest {
    /// Shows through at the border of forests.
    pub ground: Terrain,
    pub floors: [Terrain; 2],
    /// Terrains with trees.
    pub trees: [Terrain; 2],
}

impl Forest {
    pub fn new(
        ground: impl Into<Terrain>,
        floor1: impl Into<Terrain>,
        floor2: impl Into<Terrain>,
        trees1: impl Into<Terrain>,
        trees2: impl Into<Terrain>,
    ) -> Self {
        Self {
            ground: ground.into(),
            floors: [floor1.into(), floor2.into()],
            trees: [trees1.into(), trees2.into()],
        }
    }
}

/// Numbers of the three steps in which mines are spread fairly.
struct MineCounts {
    large: f64,
    small: f64,
    /// Small ones that may be anywhere.
    random: f64,
}

/// A mine: the things that belong to it.
pub type Mine = Vec<Item>;

impl RandomMap<'_> {
    fn create_forests_of_size(&self, forest: Forest, constraint: Constraint, class: TileClass, count: impl Amount + Copy, trees: f64) {
        let Forest {
            ground,
            floors: [floor1, floor2],
            trees: [trees1, trees2],
        } = forest;
        self.log("Creating forests");
        for (floor, trees_here) in [(floor2, trees1), (floor1, trees2)] {
            let border = Terrain::from([floor, ground, trees_here]);
            let inside = Terrain::from([floor, trees_here]);
            self.create_areas(
                chain(1, self.scale(3, 5).floor(), trees, 0.5),
                (layered(terrains![border, inside], &[2.0]), mark(class)),
                &constraint,
                count,
            );
        }
    }

    /// Forests with this many trees altogether; there are more of them with more players.
    pub fn create_forests(&self, forest: Forest, constraint: impl Into<Constraint>, class: TileClass, trees: impl Number) {
        self.create_forests_stubbornly(forest, constraint, class, trees, 10);
    }

    /// Like the usual forests, with a number of retries for every one that finds no room.
    pub fn create_forests_stubbornly(
        &self,
        forest: Forest,
        constraint: impl Into<Constraint>,
        class: TileClass,
        trees: impl Number,
        retries: impl Number,
    ) {
        let count = (trees.number() / (self.scale(3, 6) * self.player_count() as f64 * 2.0)).floor();
        if count > 0.0 {
            self.create_forests_of_size(forest, constraint.into(), class, (count, retries.number()), trees.number() / count);
        }
    }

    /// Forests with this many trees altogether; their number depends on the size of the map alone.
    pub fn create_default_forests(&self, forest: Forest, constraint: impl Into<Constraint>, class: TileClass, trees: impl Number) {
        let count = self.scale(8, 36);
        self.create_forests_of_size(forest, constraint.into(), class, count, trees.number() / count);
    }

    /// Single trees, equally many of every kind.
    pub fn create_straggler_trees(&self, trees: &[Name], constraint: impl Into<Constraint>, class: TileClass, count: impl Number) {
        self.log("Creating straggler trees");
        let constraint = constraint.into();
        for tree in trees {
            self.scatter(
                &group([item(tree, 1, 1, 0, 3)]).marking(class),
                &constraint,
                (count.number() / trees.len() as f64).floor(),
            );
        }
    }

    /// Mines of every kind at the usual number of places.
    pub fn create_mines(&self, mines: impl IntoIterator<Item = Mine>, constraint: impl Into<Constraint>, class: TileClass) {
        self.create_some_mines(mines, constraint, class, self.scale(4, 16));
    }

    /// Mines of every kind at the given number of places.
    pub fn create_some_mines(
        &self,
        mines: impl IntoIterator<Item = Mine>,
        constraint: impl Into<Constraint>,
        class: TileClass,
        count: impl Number,
    ) {
        let constraint = constraint.into();
        for mine in mines {
            self.scatter(&group(mine).marking(class), &constraint, count);
        }
    }

    /// Large mines far away from each other, then small ones less far and a few anywhere.
    fn create_balanced_mines(&self, small: Name, large: Name, class: TileClass, constraint: Constraint, counts: MineCounts) {
        let vary = |count: f64| round(count * self.random.float(1.0 - 0.05, 1.0 + 0.05));
        let (large_count, small_count, random_count) = (vary(counts.large), vary(counts.small), vary(counts.random));
        let place = |mine: Item, distance: f64, count: f64, retries: i32| {
            self.place_groups(
                &group([mine]).marking(class),
                avoid![class, distance] & constraint.clone(),
                (count, retries),
            );
        };
        place(item(large, 1, 1, 0, 1), self.scale(25, 50), large_count, 100);
        place(item(small, 2, 3, 0, 2), self.scale(18, 35), small_count, 50);
        place(item(small, 1, 2, 0, 2), 5.0, random_count, 50);
    }

    /// About 40 000 metal for two players on a small map and 140 000 for eight on a normal one. Few players have more small mines.
    pub fn create_metal_mines(&self, small: Name, large: Name, class: TileClass, constraint: impl Into<Constraint>, factor: impl Number) {
        let factor = factor.number();
        let counts = MineCounts {
            large: self.scale(1, 9).max(self.player_count() as f64 * 1.8 - 0.8) * factor,
            small: self.scale(4, 12) * factor,
            random: self.scale(1, 8) * factor,
        };
        self.create_balanced_mines(small, large, class, constraint.into(), counts);
    }

    /// A little less than there is metal.
    pub fn create_stone_mines(&self, small: Name, large: Name, class: TileClass, constraint: impl Into<Constraint>, factor: impl Number) {
        let factor = factor.number();
        let counts = MineCounts {
            large: self.scale(1, 9).max(self.player_count() as f64 * 1.25) * factor,
            small: self.scale(1, 8) * factor,
            random: self.scale(1, 8) * factor,
        };
        self.create_balanced_mines(small, large, class, constraint.into(), counts);
    }

    /// Small mines on three quarters of a circle.
    pub fn create_mine_formation(&self, position: Vec2, template: Name, terrain: impl Into<Terrain>) {
        const RADIUS: f64 = 2.5;
        const COUNT: usize = 8;
        self.create_area(
            chain(RADIUS / 2.0, RADIUS, 2, f64::INFINITY).starting_with(&[5.0]).at(position),
            cover(terrain),
            ANYWHERE,
        );
        let mut angle = self.random.angle();
        for _ in 0..COUNT {
            let place = around(position, RADIUS + self.random.float(0, 1), angle).round();
            self.place(template, 0, place, self.random.angle());
            angle += 3.0 / 2.0 * PI / COUNT as f64;
        }
    }

    /// Groups of animals or bushes and at how many places each of them is tried.
    pub fn create_food<N: Number>(
        &self,
        food: impl IntoIterator<Item = (Vec<Item>, N)>,
        constraint: impl Into<Constraint>,
        class: impl Into<Option<TileClass>>,
    ) {
        self.log("Creating food");
        let (constraint, class) = (constraint.into(), class.into());
        for (items, count) in food {
            self.scatter(&group(items).marking(class), &constraint, count);
        }
    }

    /// Groups of things to look at and at how many places each of them is tried.
    pub fn create_decoration<N: Number>(&self, things: impl IntoIterator<Item = (Vec<Item>, N)>, constraint: impl Into<Constraint>) {
        self.log("Creating decoration");
        let constraint = constraint.into();
        for (items, count) in things {
            self.scatter(&group(items), &constraint, count);
        }
    }

    /// Place docks next to large waters, wherever these are.
    pub fn place_docks(&self, docks: &Docks, constraint: impl Into<Constraint>) {
        let constraint = constraint.into();
        let circle = || disk(self.tiles(0.5) - 10.0).at(self.center());
        let search_start = self.create_area(circle(), (), avoid![docks.water, 6]);
        let search_end = self.create_area(circle(), (), stay![docks.water, 20]);
        if search_end.is_empty() || search_start.is_empty() {
            return;
        }
        let shore = search_end.border();
        for _ in times(docks.count) {
            for _ in 0..docks.retries {
                let land = *self.random.pick(search_start.points());
                let water = shore.closest_point_to(land).expect("there is water");
                let Some(position) = self.find_height(water, land, docks.heights.0, docks.heights.1, docks.offset) else {
                    continue;
                };
                let position = position.round();
                if !self.is_tile(position) || !constraint.allows(self, position) {
                    continue;
                }
                let near_water = disk(8).place_around(self, position, &stay![docks.water, 0]).unwrap_or_default();
                let angle = position.angle_to(Vec2::average(&near_water));
                self.place(docks.template, docks.player, position, -angle + PI / 2.0);
                self.mark(docks.class, position);
                break;
            }
        }
    }
}

/// Where docks are wanted.
pub struct Docks {
    pub template: Name,
    pub player: usize,
    pub count: f64,
    /// Class of the water.
    pub water: TileClass,
    /// Class for the places of docks.
    pub class: TileClass,
    /// Lowest and highest ground for docks.
    pub heights: (f64, f64),
    /// Tiles that docks are moved towards the water.
    pub offset: f64,
    /// Places that are tried for every dock.
    pub retries: usize,
}
