//! The shapes that the land of the unknown map can have.
use super::super::common::*;

pub const HEIGHT_LAND: f64 = 3.0;
pub const HEIGHT_CLIFF: f64 = 3.12;

type Shape = fn(&mut Landscape);

const SHAPES: &[(&str, Shape)] = &[
    ("Archipelago", |land| land.shape_archipelago()),
    ("Continent", |land| land.shape_continent()),
    ("CentralSea", |land| land.shape_central_sea(false)),
    ("Isthmus", |land| land.shape_central_sea(true)),
    ("CentralRiverLand", |land| land.shape_central_river(true)),
    ("CentralRiverNaval", |land| land.shape_central_river(false)),
    ("RiversAndLake", |land| land.shape_rivers_and_lake()),
    ("EdgeSeas", |land| land.shape_edge_seas()),
    ("Gulf", |land| land.shape_gulf()),
    ("Lakes", |land| land.shape_lakes()),
    ("Passes", |land| land.shape_passes()),
    ("Lowlands", |land| land.shape_lowlands()),
    ("Mainland", |land| land.shape_mainland()),
];

/// How much ground belongs to a player before the land gets its shape.
#[derive(PartialEq)]
enum Territory {
    CivicCentre,
    Large,
}

pub struct Landscape<'a> {
    pub map: &'a RandomMap<'a>,
    pub player: TileClass,
    pub territory: TileClass,
    pub water: TileClass,
    pub land: TileClass,
    pub shallow: TileClass,
    /// Here is no shore.
    pub peninsula: TileClass,
    /// Without places on nomad maps, there the units get theirs after everything else.
    pub players: Placement,
    pub treasures: bool,
    pub defence: Defence,
}

impl<'a> Landscape<'a> {
    pub fn new(map: &'a RandomMap<'a>, player: TileClass, water: TileClass, land: TileClass) -> Self {
        Self {
            map,
            player,
            territory: map.new_class(),
            water,
            land,
            shallow: map.new_class(),
            peninsula: map.new_class(),
            players: Placement::new(map.players_by_team(), Vec::new()),
            treasures: false,
            defence: Defence::Walls,
        }
    }

    /// The shape of the settings or a random one.
    pub fn shape(&mut self) {
        let wanted = SHAPES.iter().find(|(name, _)| self.map.settings.landscape == *name);
        let (_, shape) = wanted.unwrap_or_else(|| self.map.random.pick(SHAPES));
        shape(self);
    }

    fn raise(&self) -> impl Painter + 'static {
        (level(HEIGHT_LAND, 4), mark(self.land))
    }

    /// Everything is land.
    fn fill(&self) {
        self.map.create_area(Everywhere, flat(HEIGHT_LAND), ANYWHERE);
    }

    /// Give the players their places and keep steep ground and resources away from them.
    fn settle(&mut self, players: Placement, territory: Territory) {
        for &position in &players.positions {
            self.map.mark_civic_centre(position, self.player);
            if territory == Territory::Large {
                self.map.create_area(
                    clump(disk_area(self.map.scale(17, 29) / 3.0), 0.6, 0.3, f64::INFINITY).at(position),
                    mark(self.territory),
                    ANYWHERE,
                );
            }
        }
        self.players = players;
    }

    /// Both ends of a river through the middle.
    fn river_ends(&self, angle: f64) -> [Vec2; 2] {
        let center = self.map.center();
        [vec2(1, center.y), vec2(self.map.size() - 1.0, center.y)].map(|end| end.rotate_around(angle, center))
    }

    fn create_extensions_or_islands(&self) {
        let map = self.map;
        let kind = map.random.whole(1, 3);
        if kind == 1.0 {
            map.log("Creating islands");
            let radius = map.random.whole(map.scale(8, 15), map.scale(15, 23));
            map.create_areas(
                clump(radius.powi(2), 0.8, 0.1, map.random.float(0, 0.2)),
                self.raise(),
                avoid![self.land, 3, self.player, 3],
                map.scale(2, 5) * map.random.whole(8, 14),
            );
        } else if kind == 2.0 {
            map.log("Creating extentions");
            map.create_areas(
                chain(map.scale(4, 7).floor(), map.scale(7, 10).floor(), map.scale(16, 40).floor(), 0.07),
                self.raise(),
                ANYWHERE,
                map.scale(2, 5) * map.random.whole(8, 14),
            );
        }
    }

    fn fray_shore(&self, water_height: f64, class: TileClass, distance: f64, inwards: bool) {
        let map = self.map;
        map.log("Creating shore jaggedness");
        let place = avoid![self.player, 20, self.peninsula, 20] & border(class, distance, distance);
        let amount = (map.scale(7, 130) * 2.0, 150);
        let patch = || chain(2, map.scale(4, 6).floor(), 15, f64::INFINITY);
        if inwards {
            map.create_areas(patch(), (level(water_height, 4), unmark(self.land)), &place, amount);
        }
        map.create_areas(patch(), self.raise(), &place, amount);
    }

    /// Chain of islands or many separate islands.
    fn shape_archipelago(&mut self) {
        let map = self.map;
        self.defence = Defence::Towers;
        self.treasures = true;
        let players = map.place_in_any_circle(map.tiles(0.35));
        let places = players.positions.clone();
        if !map.settings.nomad {
            self.settle(players, Territory::Large);
        }

        map.log("Creating islands");
        let island_size = disk_area(map.scale(17, 29));
        for place in places {
            map.create_area(
                clump(island_size, 0.8, 0.1, f64::INFINITY).at(place),
                level(HEIGHT_LAND, 4),
                ANYWHERE,
            );
        }

        let kind = map.random.whole(1, if map.settings.nomad { 2 } else { 3 });
        if kind == 1.0 {
            map.log("Creating archipelago");
            map.create_areas(
                clump(island_size * map.random.float(0.8, 1.2), 0.8, 0.1, f64::INFINITY),
                self.raise(),
                ANYWHERE,
                map.scale(2, 5) * map.random.whole(8, 14),
            );
            map.log("Creating shore jaggedness with small puddles");
            map.create_areas(
                clump(map.scale(15, 80), 0.2, 0.1, f64::INFINITY),
                self.raise(),
                border(self.land, 6, 3),
                (map.scale(12, 130) * 2.0, 150),
            );
        } else if kind == 2.0 {
            map.log("Creating islands");
            map.create_areas(
                clump(island_size * map.random.float(0.6, 1.4), 0.8, 0.1, map.random.float(0.0, 0.2)),
                self.raise(),
                avoid![self.land, 3, self.territory, 3],
                map.scale(6, 10) * map.random.whole(8, 14),
            );
            map.log("Creating small islands");
            map.create_areas(
                clump(island_size * map.random.float(0.3, 0.7), 0.8, 0.1, 0.07),
                (level(HEIGHT_LAND, 6), mark(self.land)),
                avoid![self.land, 3, self.territory, 3],
                (map.scale(2, 6) * map.random.whole(6, 15), 25),
            );
        } else {
            map.log("Creating tight islands");
            map.create_areas(
                clump(island_size * map.random.float(0.8, 1.2), 0.8, 0.1, f64::INFINITY),
                self.raise(),
                avoid![self.land, map.random.whole(8, 16), self.territory, 3],
                map.scale(2, 5) * map.random.whole(8, 14),
            );
        }
    }

    /// A disk of land with water around it.
    fn shape_continent(&mut self) {
        let map = self.map;
        if !map.settings.nomad {
            map.log("Ensuring player area");
            self.settle(map.place_in_any_circle(map.tiles(0.25)), Territory::CivicCentre);
            for &position in &self.players.positions {
                map.create_area(
                    chain(2, map.scale(5, 9).floor(), map.scale(5, 20).floor(), f64::INFINITY)
                        .starting_with(&[map.scale(23, 50).floor()])
                        .at(position),
                    self.raise(),
                    ANYWHERE,
                );
            }
        }

        map.log("Creating continent");
        let continent = |place| clump(disk_area(map.tiles(0.38)), 0.9, 0.09, f64::INFINITY).at(place);
        map.create_area(continent(map.center()), self.raise(), ANYWHERE);

        if map.random.chance(1.0 / 3.0) {
            map.log("Creating peninsula (i.e. half the map not being surrounded by water)");
            let angle = map.random.angle();
            map.create_area(continent(around(map.center(), map.tiles(0.25), angle)), self.raise(), ANYWHERE);
            map.log("Remembering to not paint shorelines into the peninsula");
            map.create_area(
                clump(disk_area(map.tiles(0.33)), 0.9, 0.01, f64::INFINITY).at(around(map.center(), map.tiles(0.35), angle)),
                mark(self.peninsula),
                ANYWHERE,
            );
        }
        self.fray_shore(-5.0, self.land, 7.0, true);
    }

    /// A huge river through the middle, with a narrow piece of land across it if there is an isthmus.
    fn shape_central_sea(&mut self, isthmus: bool) {
        let map = self.map;
        let start_angle = map.random.angle();
        let [start, end] = self.river_ends(start_angle);
        map.create_river(&River {
            start,
            end,
            width: map.tiles(map.scale(0.27, 0.42) + map.random.float(0, 0.08)),
            fade: map.scale(3, 12),
            bed: -3.0,
            land: HEIGHT_LAND,
            meander_short: 20.0,
            in_water: Some(&|position, height, _| {
                if height < 0.0 {
                    map.mark(self.water, position);
                }
            }),
            on_land: Some(&|position, _, _| {
                map.set_height(position, 3.1);
                map.mark(self.land, position);
            }),
            ..River::default()
        });

        if !map.settings.nomad {
            self.settle(
                map.place_beside_river(start_angle + PI / 2.0, map.tiles(0.6)),
                Territory::CivicCentre,
            );
        }

        if isthmus {
            map.log("Creating isthmus (i.e. connecting the two riversides with a big land passage)");
            let [start, end] = self.river_ends(start_angle + PI / 2.0);
            let width = map.scale(map.random.whole(16, 24), map.random.whole(100, 140));
            map.create_area(
                path(start, end, width, 0.5, 3.0 * map.scale(1, 4), 0.1, 0.01, 0),
                (self.raise(), unmark(self.water)),
                ANYWHERE,
            );
        }
        self.create_extensions_or_islands();
    }

    /// A small river through the middle that land units can cross if there are shallows.
    fn shape_central_river(&mut self, shallows: bool) {
        const HEIGHT_WATER: f64 = -4.0;
        const HEIGHT_SHALLOW: f64 = -2.0;
        let map = self.map;
        self.fill();
        let start_angle = map.random.angle();
        if !map.settings.nomad {
            self.settle(map.place_beside_river(start_angle + PI / 2.0, map.tiles(0.5)), Territory::Large);
        }

        map.log("Creating the main river");
        let [start, end] = self.river_ends(start_angle);
        map.create_area(
            path(start, end, map.scale(14, 24), 0.5, map.scale(3, 12), 0.1, 0.01, 0),
            level(HEIGHT_WATER, 4),
            avoid![self.territory, 4],
        );
        map.log("Creating small water spots at the map border to ensure separation of players");
        for place in [start, end] {
            map.create_area(
                clump(disk_area(map.scale(5, 10)), 0.95, 0.6, f64::INFINITY).at(place),
                level(HEIGHT_WATER, 2),
                avoid![self.territory, 8],
            );
        }

        if shallows {
            map.log("Creating the shallows of the main river");
            let mut count = 0.0;
            while count <= map.random.whole(1, map.scale(4, 8)) {
                let location = map.tiles(map.random.float(0.15, 0.85));
                map.create_passage(&Passage {
                    start: vec2(location, map.size()).rotate_around(start_angle, map.center()),
                    end: vec2(location, 0).rotate_around(start_angle, map.center()),
                    start_width: map.scale(8, 12),
                    end_width: map.scale(8, 12),
                    smooth_width: 2.0,
                    start_height: Some(HEIGHT_SHALLOW),
                    end_height: Some(HEIGHT_SHALLOW),
                    constraint: height(f64::NEG_INFINITY, HEIGHT_SHALLOW),
                    class: Some(self.shallow),
                    ..Passage::default()
                });
                count += 1.0;
            }
        }

        if map.random.chance(2.0 / 3.0) {
            map.create_tributaries(
                &Tributaries {
                    angle: start_angle,
                    count: map.random.whole(8, map.scale(12, 16)),
                    width: map.scale(10, 20),
                    bed: -4.0,
                    heights: (-6.0, -1.5),
                    max_angle: PI / 5.0,
                    class: self.water,
                    shallows: Some(self.shallow),
                },
                avoid![self.territory, 3],
            );
        }
    }

    /// A lake in the middle and rivers between the players.
    fn shape_rivers_and_lake(&mut self) {
        const HEIGHT_WATER: f64 = -4.0;
        let map = self.map;
        let lake = |share: f64| clump(disk_area(map.tiles(share)), 0.7, 0.1, f64::INFINITY).at(map.center());
        let water = self.water;
        let flood = |smooth: f64| (level(HEIGHT_WATER, smooth), mark(water));
        self.fill();
        let (has_players, mut start_angle) = (!map.settings.nomad, 0.0);
        if has_players {
            let players = map.place_in_any_circle(map.tiles(0.35));
            start_angle = players.start_angle;
            self.settle(players, Territory::CivicCentre);
        }

        let has_lake = map.random.chance(3.0 / 4.0);
        if has_lake {
            map.log("Creating lake");
            map.create_area(lake(0.17), flood(4.0), ANYWHERE);
            self.fray_shore(HEIGHT_WATER, self.water, 3.0, true);
        }

        if has_players {
            map.log("Creating small rivers separating players");
            for river in self.between_players(start_angle) {
                map.create_area(
                    path(map.center(), river, map.scale(14, 24), 0.4, 3.0 * map.scale(1, 3), 0.2, 0.05, 0),
                    flood(4.0),
                    avoid![self.player, 5],
                );
                map.create_area(
                    clump(disk_area(map.scale(4, 22)), 0.95, 0.6, f64::INFINITY).at(river),
                    flood(0.0),
                    avoid![self.player, 5],
                );
            }
        }
        map.log("Creating small lake");
        map.create_area(lake(0.04), flood(4.0), ANYWHERE);

        if has_players && has_lake && map.random.chance(2.0 / 3.0) {
            map.log("Creating small central island");
            map.create_area(lake(0.05), (level(HEIGHT_LAND, 4), mark(self.water)), ANYWHERE);
        }
    }

    /// Places at the border of the map between the players.
    fn between_players(&self, start_angle: f64) -> Vec<Vec2> {
        let count = self.map.player_count();
        points_on_circle(count, start_angle + PI / count as f64, self.map.tiles(0.5), self.map.center()).0
    }

    /// Players on a strip of land with the sea on one or on both sides.
    fn shape_edge_seas(&mut self) {
        const HEIGHT_WATER: f64 = -4.0;
        let map = self.map;
        self.fill();
        let start_angle = map.random.angle();
        if !map.settings.nomad {
            let ids = map.players_by_team();
            let places = map.places_on_lines(start_angle + PI / 2.0, map.center(), map.tiles(0.2));
            self.settle(Placement::new(ids, places), Territory::CivicCentre);
        }

        for &side in map.random.pick::<&[f64]>(&[&[0.0], &[PI], &[0.0, PI]]).iter() {
            map.create_river(&River {
                parallel: true,
                start: vec2(0, map.size()).rotate_around(side + start_angle, map.center()),
                end: vec2(0, 0).rotate_around(side + start_angle, map.center()),
                width: map.scale(80, map.random.float(270, 320)),
                fade: map.scale(2, 8),
                bed: HEIGHT_WATER,
                land: HEIGHT_LAND,
                meander_short: 20.0,
                ..River::default()
            });
        }
        self.create_extensions_or_islands();
        map.mark_heights(0, HEIGHT_CLIFF, Limits::Lowest, self.land);
        self.fray_shore(HEIGHT_WATER, self.land, 7.0, false);
    }

    /// Land like a crescent moon.
    fn shape_gulf(&mut self) {
        let map = self.map;
        self.fill();
        let start_angle = map.random.angle();
        if !map.settings.nomad {
            map.log("Determining player locations");
            let last = map.player_count() as f64 - 1.0;
            let angle = |i: f64| start_angle + 2.0 / 3.0 * PI * (-1.0 + if last == 0.0 { 1.0 } else { 2.0 * i / last });
            let (places, _) = map.places_with_angles(map.tiles(0.35), map.center(), angle);
            self.settle(Placement::new(self.players.ids.clone(), places), Territory::Large);
        }

        for (radius, distance) in [(0.16, 0.0), (0.2, 0.2), (0.22, 0.49)] {
            let place = (map.center() - vec2(map.tiles(distance), 0).rotate(-start_angle)).round();
            map.create_area(
                clump(disk_area(map.tiles(radius)), 0.7, 0.05, f64::INFINITY).at(place),
                (level(-3, 4), mark(self.water)),
                avoid![self.territory, map.base_radius()],
            );
        }
    }

    fn shape_lakes(&mut self) {
        let map = self.map;
        self.fill();
        if !map.settings.nomad {
            self.settle(map.place_in_any_circle(map.tiles(0.35)), Territory::Large);
        }
        map.log("Creating lakes");
        let mut place = avoid![self.territory, 12];
        if map.random.coin() {
            place = place & avoid![self.water, 8];
        }
        map.create_areas(
            clump(map.scale(160, 700), 0.2, 0.1, f64::INFINITY),
            (level(-5, 5), mark(self.water)),
            place,
            map.scale(5, 16),
        );
    }

    /// Mountains with a small passage to each of the two neighbours.
    fn shape_passes(&mut self) {
        const HEIGHT_MOUNTAIN: f64 = 24.0;
        let map = self.map;
        let count = map.player_count();
        self.fill();
        let start_angle = self.settle_in_circle();

        map.log("Creating a mountain range between neighboring players");
        let way = |start: Vec2, end: Vec2| path(start, end, map.scale(14, 24), 0.4, 3.0 * map.scale(1, 3), 0.2, 0.05, 0);
        for mountain in self.between_players(start_angle) {
            // With smoother slopes one of the players often could walk over the mountains
            map.create_area(
                way(map.center(), mountain),
                (level(HEIGHT_MOUNTAIN, 1), mark(self.water)),
                avoid![self.player, 5],
            );
            map.create_area(
                clump(disk_area(map.scale(4, 22)), 0.95, 0.6, f64::INFINITY).at(mountain),
                level(HEIGHT_MOUNTAIN, 0),
                avoid![self.player, 5],
            );
        }

        map.log("Creating passages between neighboring players");
        // Nomads have no places yet, so only two of them can get passages.
        if count == 2 || count > 2 && !map.settings.nomad {
            let halves = points_on_circle(count * 3, start_angle, map.tiles(0.35), map.center()).0;
            for i in 0..count {
                let places = &self.players.positions;
                // With more than two players the passage begins at the players, so that it does not end inside of a mountain
                let (start, end) = if count == 2 {
                    (halves[3 * i + 1], halves[3 * i + 2])
                } else {
                    (places[i], places[(i + 1) % count])
                };
                map.create_area(way(start, end), level(HEIGHT_LAND, 2), ANYWHERE);
            }
        }

        let middle = |share: f64| clump(disk_area(map.tiles(share)), 0.7, 0.1, f64::INFINITY).at(map.center());
        if map.random.chance(2.0 / 5.0) {
            map.log("Create central lake");
            map.create_area(middle(0.1), (level(-4, 3), mark(self.water)), ANYWHERE);
        } else {
            map.log("Fill area between the paths");
            map.create_area(middle(0.05), (level(HEIGHT_MOUNTAIN, 4), mark(self.water)), ANYWHERE);
        }
    }

    /// Players in a circle, even if they are only planned. Gives the angle of the first one.
    fn settle_in_circle(&mut self) -> f64 {
        let map = self.map;
        if map.settings.nomad {
            return map.random.angle();
        }
        let players = map.place_in_any_circle(map.tiles(0.35));
        let start_angle = players.start_angle;
        self.settle(players, Territory::CivicCentre);
        start_angle
    }

    /// Small valleys for the players and a large one in the middle, enclosed by mountains.
    fn shape_lowlands(&mut self) {
        let map = self.map;
        map.log("Creating mountain that is going to separate players");
        map.create_area(Everywhere, flat(30), ANYWHERE);
        let start_angle = self.settle_in_circle();

        map.log("Creating valleys enclosed by the mountain");
        let count = map.player_count();
        let has_room = [(128.0, 2), (192.0, 3), (320.0, 4), (384.0, 5), (448.0, 6)]
            .iter()
            .any(|&(size, players)| map.size() >= size && count <= players);
        let valleys = if has_room { count * 2 } else { count };

        map.log("Creating player valley");
        for valley in points_on_circle(valleys, start_angle, map.tiles(0.35), map.center()).0 {
            map.create_area(
                clump(disk_area(map.scale(18, 32)), 0.65, 0.1, f64::INFINITY).at(valley),
                (level(HEIGHT_LAND, 2), mark(self.land)),
                ANYWHERE,
            );
            map.create_area(
                path(map.center(), valley, map.scale(14, 24), 0.4, 3.0 * map.scale(1, 3), 0.2, 0.05, 0),
                (level(HEIGHT_LAND, 4), mark(self.water)),
                ANYWHERE,
            );
        }

        map.log("Creating the big central area");
        map.create_area(
            clump(disk_area(map.tiles(0.18)), 0.7, 0.1, f64::INFINITY).at(map.center()),
            (level(HEIGHT_LAND, 4), mark(self.water)),
            ANYWHERE,
        );
    }

    fn shape_mainland(&mut self) {
        self.fill();
        if !self.map.settings.nomad {
            self.settle(self.map.place_in_any_circle(self.map.tiles(0.35)), Territory::CivicCentre);
        }
    }
}
