//! Alpine Passes: every player lives in a valley of its own. High passes lead to the neighbours, a lake lies where all valleys meet.
use super::common::*;

/// A way through the mountains.
struct Valley {
    points: Vec<Vec2>,
    /// Half the width of the flat ground in tiles.
    width: f64,
    /// Height of the pass in its middle.
    pass: f64,
    /// How far from both of its ends the ground stays low, in tiles.
    low: [f64; 2],
}

impl Valley {
    /// Distance from the flat ground of the valley and how high the ground is there.
    fn measure(&self, at: Vec2) -> (f64, f64) {
        let mut best = (f64::INFINITY, 0.0);
        let mut walked = 0.0;
        for ends in self.points.windows(2) {
            let way = ends[1] - ends[0];
            let share = ((at - ends[0]).dot(way) / way.length_squared().max(1e-6)).clamp(0.0, 1.0);
            let distance = at.distance_to(ends[0] + way * share);
            if distance < best.0 {
                best = (distance, walked + share * way.length());
            }
            walked += way.length();
        }
        let climb = (walked - self.low[0] - self.low[1]).max(1.0);
        let arch = libm::sin(PI * ((best.1 - self.low[0]) / climb).clamp(0.0, 1.0));
        // A pass is narrower than the valleys that it joins.
        (best.0 - self.width * (1.0 - 0.3 * arch), self.pass * arch * arch)
    }
}

fn smooth_step(t: f64) -> f64 {
    let t = t.clamp(0.0, 1.0);
    t * t * (3.0 - 2.0 * t)
}

pub fn generate(map: &RandomMap) {
    let biome = map.biome();
    let forest_floor = biome.terrain("forestFloor");
    let snow = biome.terrain("snowLimited");
    let half_snow = biome.terrain("halfSnow");
    let forest = mix![grown(forest_floor, biome.tree1), forest_floor];
    map.start(3, biome.main_terrain);

    let count = map.player_count();
    let center = map.center();
    let player = map.new_class();
    let mountain = map.new_class();
    let water = map.new_class();
    let forests = map.new_class();
    let dirt = map.new_class();
    let rock = map.new_class();
    let metal = map.new_class();
    let food = map.new_class();
    let base_resource = map.new_class();
    let players = map.place_in_any_circle(map.tiles(0.34));
    map.progress(5);

    map.log("Raising the mountains");
    let home = map.scale(24, 34);
    let width = map.scale(8, 14);
    let bowl = map.scale(15, 34);
    let bend = |from: Vec2, to: Vec2, share: f64| {
        let side = (to - from).perpendicular().normalize();
        from + (to - from) * share + side * map.random.float(-0.09, 0.09) * from.distance_to(to)
    };
    let mut valleys = Vec::new();
    let homes = &players.positions;
    for (i, &from) in homes.iter().enumerate() {
        valleys.push(Valley { points: vec![from, from], width: home, pass: 0.0, low: [0.0; 2] });
        valleys.push(Valley { points: vec![from, bend(from, center, 0.4), bend(from, center, 0.75), center], width: width * 1.2, pass: 7.0, low: [home, bowl] });
        // Two players have only one way between their homes besides the one over the middle.
        let to = homes[(i + 1) % count];
        if count > 1 && (count > 2 || i == 0) {
            let out = |share: f64| {
                let straight = from + (to - from) * share;
                let away = if count == 2 { (to - from).perpendicular().normalize() } else { (straight - center).normalize() };
                straight + away * map.tiles(if count == 2 { 0.26 } else { 0.06 })
            };
            valleys.push(Valley { points: vec![from, out(0.25), out(0.5), out(0.75), to], width, pass: map.scale(13, 19), low: [home * 0.9; 2] });
        }
    }
    valleys.push(Valley { points: vec![center, center], width: bowl, pass: 0.0, low: [0.0; 2] });

    let size = map.size();
    let noise = |waves: f64| Noise::new(&map.random, waves * map.scale(1, 2.4));
    let (wide, middle, fine, ground) = (noise(4.0), noise(7.0), noise(13.0), noise(16.0));
    let ramp = map.scale(17, 34);
    let peaks = map.scale(44, 66);
    // Sharp ridges: noise that is folded in its middle.
    let fold = |value: f64| 1.0 - (2.0 * value - 1.0).abs() * 2.0;
    let crooked = |at: Vec2| {
        // A wavy border, because no valley is as straight as a street.
        let (u, v) = (at.x / size, at.y / size);
        at + vec2(wide.at(u, v) - 0.5, wide.at(v, u) - 0.5) * map.scale(14, 26) + vec2(fine.at(u, v) - 0.5, fine.at(v, u) - 0.5) * 7.0
    };
    let away = |at: Vec2| valleys.iter().map(|valley| valley.measure(crooked(at)).0).fold(f64::INFINITY, f64::min);
    map.set_heights(&Heights::new(size as usize + 1, |x, y| {
        let at = vec2(x, y);
        let (u, v) = (at.x / size, at.y / size);
        let rough = 0.62 + 0.26 * fold(wide.at(v, u)) + 0.2 * fold(middle.at(u, v)) + 0.1 * fold(fine.at(v, u));
        // Every valley cuts its own shape into the mountains. Where they meet, the lowest ground wins, but without an edge.
        const SOFT: f64 = 2.2;
        let lowest: f64 = valleys
            .iter()
            .map(|valley| {
                let (distance, height) = valley.measure(crooked(at));
                libm::exp(-(height + peaks * smooth_step(distance / ramp) * rough) / SOFT)
            })
            .sum();
        3.6 - SOFT * libm::log(lowest) + 1.8 * (ground.at(u, v) - 0.4)
    }));
    map.create_area(clump(disk_area(bowl * 0.6), 0.85, 0.15, f64::INFINITY).at(center), (level(-4, 5), mark(water)), ANYWHERE);
    for &home in homes {
        map.create_area(clump(disk_area(17), 0.9, 0.2, f64::INFINITY).at(home), level(3.5, 7), ANYWHERE);
    }
    map.progress(25);

    map.log("Painting the mountains");
    let everywhere = |condition: &dyn Fn(Vec2) -> bool| {
        let side = 0..map.size() as usize;
        Area::new(side.clone().flat_map(|x| side.clone().map(move |y| vec2(x, y))).filter(|at| condition(*at)).collect())
    };
    let paint = |area: Area, painter: &dyn Painter| painter.paint(map, &area);
    let edge = |at: Vec2| 3.0 * (fine.at(at.y / size, at.x / size) - 0.5);
    let snowline = 26.0;
    paint(everywhere(&|at| map.height(at) > 15.0 + 2.0 * edge(at)), &cover(biome.tier2_terrain));
    paint(everywhere(&|at| map.height(at) > snowline - 5.0 + 2.0 * edge(at)), &cover(half_snow));
    paint(everywhere(&|at| map.height(at) > snowline + 2.0 * edge(at)), &cover(snow));
    paint(everywhere(&|at| map.slope(at) > 1.9 + 0.2 * edge(at) && map.height(at) > 3.0), &cover(biome.cliff));
    paint(everywhere(&|at| away(at) > ramp * 0.16 || map.slope(at) > 1.7), &mark(mountain));
    map.cover_heights(-8, 1, Limits::Both, biome.water);
    map.cover_heights(1, 2.4, Limits::Highest, biome.shore);
    map.progress(40);

    map.place_bases(
        &players,
        &Base {
            city: Some(City::new(biome.road_wild, biome.road)),
            animals: Some(Animals::chicken()),
            berries: Some(Berries::new(biome.fruit_bush)),
            mines: Some(Mines::new([biome.metal_large, biome.stone_large])),
            trees: Some(Trees::usual(biome.tree1)),
            decoration: Some(Decoration::new(biome.grass_short)),
            ..Base::new(player, base_resource)
        },
    );
    map.progress(50);

    map.log("Creating forests");
    let (forest_trees, straggler_trees) = map.tree_counts(700, 3600, 0.75);
    let number = map.scale(10, 34).floor();
    let kind = terrains![mix![forest_floor, biome.main_terrain, forest], mix![forest_floor, forest]];
    // Half of them grow in the valleys, the others climb up the slopes.
    for (away, share) in [
        (avoid![player, 15, forests, 9, mountain, 0, water, 3] & height(2.5, 40), 0.55),
        (avoid![player, 19, forests, 5, water, 3] & height(5, snowline) & slope(0, 2.4), 0.45),
    ] {
        map.create_areas(
            clump(forest_trees / number, 0.3, 0.1, 0.6),
            (layered(kind, &[2.0]), mark(forests)),
            away,
            ((number * share).ceil(), 40),
        );
    }
    map.progress(60);

    map.log("Creating mines");
    for (large, small, class, other) in [(biome.stone_large, biome.stone_small, rock, metal), (biome.metal_large, biome.metal_small, metal, rock)] {
        map.place_groups(
            &group([
                item(small, 0, 2, 0, 4).turned(0, 2.0 * PI).apart(1),
                item(large, 1, 1, 0, 4).turned(0, 2.0 * PI).apart(4),
            ])
            .marking(class),
            avoid![forests, 1, player, 19, class, 14, other, 7, mountain, 1, water, 4] & slope(0, 1.2),
            ((map.scale(3, 9) + count as f64).floor(), 80),
        );
    }
    map.progress(68);

    map.log("Creating food");
    let away = avoid![forests, 0, player, 18, mountain, 1, water, 3, metal, 4, rock, 4, food, 14] & slope(0, 1.2);
    map.create_food(
        [
            (vec![item(biome.main_huntable_animal, 5, 7, 0, 4)], 3 * count),
            (vec![item(biome.secondary_huntable_animal, 2, 3, 0, 2)], 2 * count),
            (vec![item(biome.fruit_bush, 5, 7, 0, 4)], 2 * count),
        ],
        away,
        food,
    );
    map.place_groups(
        &group([item(biome.fish, 2, 3, 0, 3)]).marking(food),
        stay![water, 3] & avoid![food, 5],
        (map.scale(2, 6).floor(), 60),
    );
    map.progress(78);

    map.log("Creating patches");
    for patch_size in [map.scale(3, 32), map.scale(5, 56)] {
        map.create_areas(
            clump(patch_size, 0.3, 0.06, 0.5),
            (layered(terrains![mix![biome.dirt, half_snow], biome.tier2_terrain], &[1.0]), mark(dirt)),
            avoid![forests, 0, mountain, 0, dirt, 5, player, 12, water, 3],
            map.scale(15, 45),
        );
    }
    map.create_straggler_trees(
        &[biome.tree1],
        avoid![forests, 1, player, 12, metal, 6, rock, 6, food, 1, water, 2] & height(2.5, snowline + 3.0) & slope(0, 2.0),
        forests,
        straggler_trees,
    );
    map.create_decoration(
        [
            (vec![item(biome.rock_medium, 1, 3, 0, 1)], map.scale_area(24)),
            (
                vec![item(biome.rock_large, 1, 2, 0, 1), item(biome.rock_medium, 1, 3, 0, 2)],
                map.scale_area(16),
            ),
            (vec![item(biome.grass_short, 1, 2, 0, 1)], map.scale_area(26)),
            (
                vec![item(biome.grass, 2, 4, 0, 1.8), item(biome.grass_short, 3, 6, 1.2, 2.5)],
                map.scale_area(26),
            ),
            (
                vec![item(biome.bush_medium, 1, 2, 0, 2), item(biome.bush_small, 2, 4, 0, 2)],
                map.scale_area(18),
            ),
        ],
        avoid![forests, 0, player, 10, water, 1] & height(2.5, snowline + 6.0) & slope(0, 3.0),
    );
    map.progress(90);

    map.place_nomads(player, avoid![forests, 1, metal, 4, rock, 4, mountain, 3, food, 2, water, 4]);
}
