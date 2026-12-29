//! Fair Mainland: open land on which everything lies equally far away from every player.
use super::common::*;

/// Every player sees the land around in the same way: angles count from the middle of the map, which lies straight ahead.
struct Mirror<'a> {
    map: &'a RandomMap<'a>,
    homes: Vec<Vec2>,
}

impl Mirror<'_> {
    fn spots(&self, turn: f64, distance: f64) -> Vec<Vec2> {
        let center = self.map.center();
        let ahead = |home: Vec2| if home.distance_to(center) < 1.0 { vec2(0, 1) } else { (center - home).normalize() };
        self.homes.iter().map(|home| *home + ahead(*home).rotate(turn) * distance).collect()
    }

    /// One place for every player at a common distance, all of them allowed and `apart` from each other.
    fn find(&self, (near, far): (f64, f64), apart: f64, border: f64, allowed: &Constraint) -> Option<Vec<Vec2>> {
        (0..400).find_map(|round| {
            // If there is no room at the wished distance the search goes on farther out.
            let distance = self.map.random.float(near, far) + f64::from(round / 100) * (far - near) * 0.5;
            let spots = self.spots(self.map.random.float(-PI, PI), distance);
            let fits = |at: &Vec2| self.map.is_inside(*at, border) && allowed.allows(self.map, at.floor());
            let clear = |i: usize| spots[..i].iter().all(|other| other.distance_to(spots[i]) >= apart);
            // Nobody gets something that lies nearer to somebody else.
            let own = |i: usize| self.homes.iter().all(|home| home.distance_to(spots[i]) >= distance * 0.98);
            ((0..spots.len()).all(|i| clear(i) && own(i)) && spots.iter().all(fits)).then_some(spots)
        })
    }

    /// The same group for everybody.
    fn give(&self, items: Vec<Item>, reach: (f64, f64), class: TileClass, allowed: &Constraint) {
        if let Some(spots) = self.find(reach, 14.0, 6.0, allowed) {
            let group = group(items).marking(class);
            for spot in spots {
                // The middle is free, only single things may touch a neighbour, so a few tries find room for all of them.
                (0..20).any(|_| self.map.place_group(&group, spot, avoid![class, 1]).is_some());
            }
        }
    }
}

pub fn generate(map: &RandomMap) {
    let biome = map.biome();
    let forest1 = mix![
        grown(biome.forest_floor2, biome.tree1),
        grown(biome.forest_floor2, biome.tree2),
        biome.forest_floor2
    ];
    let forest2 = mix![
        grown(biome.forest_floor1, biome.tree4),
        grown(biome.forest_floor1, biome.tree5),
        biome.forest_floor1
    ];
    map.start(3, biome.main_terrain);

    let players = map.player_count() as f64;
    let player = map.new_class();
    let hill = map.new_class();
    let forests = map.new_class();
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();

    let placement = map.place_by_pattern(map.tiles(0.35), map.tiles(0.1), map.random.angle());
    map.place_bases(
        &placement,
        &Base {
            city: Some(City::new(biome.road_wild, biome.road)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(biome.fruit_bush)),
            mines: Some(Mines::new([biome.metal_large, biome.stone_large])),
            trees: Some(Trees::new(biome.tree1, 5)),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(20);
    map.create_bumps(avoid![player, 20]);

    let mirror = Mirror {
        map,
        homes: placement.positions.clone(),
    };
    // Land for every player, compared to a normal map with two of them.
    let land = (map.scale_area(1) / 4.0 * 2.0 / players).clamp(0.25, 3.5);
    let reach = map.tiles(0.35).min(24.0 + 40.0 * land);

    map.log("Creating hills");
    for _ in times((4.0 * land).ceil()) {
        let (size, height) = (map.random.float(60, 150), map.random.float(14, 24));
        if let Some(spots) = mirror.find((34.0, 34.0 + reach), 30.0, 10.0, &avoid![player, 26, hill, 12]) {
            for spot in spots {
                map.create_area(
                    clump(size, 0.7, 0.2, f64::INFINITY).at(spot),
                    (layered(terrains![biome.cliff, biome.hill], &[2.0]), level(height, 2), mark(hill)),
                    avoid![player, 18],
                );
            }
        }
    }
    map.progress(35);

    map.log("Creating forests");
    let (forest_trees, straggler_trees) = biome.tree_counts(map, 1);
    let count = (6.0 * land).ceil().max(4.0);
    let size = (forest_trees / players / count * 3.0).clamp(50.0, 330.0);
    for number in times(count) {
        // The first two are near to everybody.
        let distance = if number < 2 { (27.0, 33.0) } else { (36.0, 36.0 + reach) };
        let (floor, trees) = if number % 2 == 0 { (biome.forest_floor2, forest1) } else { (biome.forest_floor1, forest2) };
        let border = mix![floor, biome.main_terrain, trees];
        if let Some(spots) = mirror.find(distance, 24.0, 5.0 + (size / PI).sqrt(), &avoid![player, 22, forests, 14, hill, 3]) {
            for spot in spots {
                map.create_area(
                    clump(size, 0.5, 0.12, f64::INFINITY).at(spot),
                    (layered(terrains![border, mix![floor, trees]], &[2.0]), mark(forests)),
                    avoid![player, 17, hill, 0],
                );
            }
        }
    }
    map.progress(50);

    map.log("Creating mines");
    let away = avoid![forests, 2, player, 20, hill, 3, metal, 12, rock, 12, food, 6];
    let large = |mine: Name, small: Name| vec![item(small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1), item(mine, 1, 1, 0, 3).turned(0, 2.0 * PI).apart(4)];
    for round in times((2.0 * land).round().max(1.0)) {
        let distance = (30.0 + 22.0 * round as f64, 38.0 + 26.0 * round as f64);
        mirror.give(large(biome.metal_large, biome.metal_small), distance, metal, &away);
        mirror.give(large(biome.stone_large, biome.stone_small), distance, rock, &away);
    }
    // One of each in the middle is worth fighting for.
    let angle = map.random.angle();
    for (mine, small, class, side) in [(biome.metal_large, biome.metal_small, metal, 0.0), (biome.stone_large, biome.stone_small, rock, PI)] {
        let spot = map.center() + vec2(9, 0).rotate(angle + side);
        if avoid![player, 24, forests, 2, hill, 3].allows(map, spot.floor()) {
            map.place_group(&group(large(mine, small)).marking(class), spot, avoid![forests, 1, hill, 1]);
        }
    }
    map.progress(65);

    map.log("Creating food");
    let away = avoid![forests, 1, player, 20, hill, 2, metal, 5, rock, 5, food, 16];
    let far = 30.0 + reach;
    mirror.give(vec![item(biome.fruit_bush, 6, 6, 0, 4)], (28.0, 36.0), food, &away);
    mirror.give(vec![item(biome.main_huntable_animal, 6, 6, 0, 4)], (28.0, 38.0), food, &away);
    for _ in times((2.0 * land).ceil()) {
        mirror.give(vec![item(biome.main_huntable_animal, 6, 6, 0, 4)], (40.0, far), food, &away);
        mirror.give(vec![item(biome.secondary_huntable_animal, 3, 3, 0, 2)], (30.0, far), food, &away);
        mirror.give(vec![item(biome.fruit_bush, 6, 6, 0, 4)], (44.0, far), food, &away);
    }
    map.progress(75);

    map.log("Creating dirt patches");
    map.create_layered_patches(
        [map.scale(3, 6), map.scale(5, 10), map.scale(8, 21)],
        terrains![
            [biome.main_terrain, biome.tier1_terrain],
            [biome.tier1_terrain, biome.tier2_terrain],
            [biome.tier2_terrain, biome.tier3_terrain]
        ],
        &[1.0, 1.0],
        avoid![forests, 0, hill, 0, dirt, 5, player, 12],
        map.scale(15, 45),
        dirt,
    );
    map.log("Creating grass patches");
    map.create_patches(
        [map.scale(2, 4), map.scale(3, 7), map.scale(5, 15)],
        biome.tier4_terrain,
        avoid![forests, 0, hill, 0, dirt, 5, player, 12],
        map.scale(15, 45),
        dirt,
    );
    let plants = if biome.id == "generic/india" { 8.0 } else { 1.0 };
    map.create_decoration(
        [
            (vec![item(biome.rock_medium, 1, 3, 0, 1)], map.scale_area(16)),
            (
                vec![item(biome.rock_large, 1, 2, 0, 1), item(biome.rock_medium, 1, 3, 0, 2)],
                map.scale_area(8),
            ),
            (vec![item(biome.grass_short, 1, 2, 0, 1)], plants * map.scale_area(13)),
            (
                vec![item(biome.grass, 2, 4, 0, 1.8), item(biome.grass_short, 3, 6, 1.2, 2.5)],
                plants * map.scale_area(13),
            ),
            (
                vec![item(biome.bush_medium, 1, 2, 0, 2), item(biome.bush_small, 2, 4, 0, 2)],
                plants * map.scale_area(13),
            ),
        ],
        avoid![forests, 0, player, 10, hill, 0],
    );
    map.progress(85);

    map.log("Creating straggler trees");
    let trees = [biome.tree1, biome.tree2, biome.tree4, biome.tree3];
    for number in times((straggler_trees / players).min(60.0)) {
        let away = avoid![forests, 5, hill, 1, player, 12, metal, 6, rock, 6, food, 1];
        mirror.give(vec![item(trees[number % trees.len()], 1, 1, 0, 2)], (18.0, far), forests, &away);
    }
    map.place_nomads(player, avoid![forests, 1, metal, 4, rock, 4, hill, 4, food, 2]);
}
