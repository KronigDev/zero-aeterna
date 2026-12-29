//! Harbor: Players start with some light fishing opportunities in the calm waters of a sheltered harbor.
use super::common::*;
use crate::scenery::*;

pub fn generate(map: &RandomMap) {
    let biome = map.biome();
    let height_sea_ground = -18.0;
    let height_land = 2.0;
    let height_offset_harbor = -11.0;
    map.start(height_land, biome.main_terrain);

    let scenery = Scenery::new(map, biome.clone());
    let c = scenery.classes;

    map.set_fog_factor(0.04);
    map.create_area(Everywhere, mark(c.land), ANYWHERE);
    map.progress(10);
    let center = map.center();
    let start_angle = map.random.angle();
    let players = map.place_as("circle", map.tiles(0.38), map.tiles(0.05), start_angle);
    scenery.place_bases(&players, Defence::Walls);
    map.progress(20);

    let add_center_lake = || {
        map.create_area(
            chain(2, map.scale(2, 12).floor(), map.scale(35, 160).floor(), f64::INFINITY)
                .starting_with(&[map.tiles(0.2).floor()])
                .at(center),
            (
                layered(terrains![biome.shore, biome.water], &[1.0]),
                level(height_sea_ground, 10),
                mark(c.water),
            ),
            avoid![c.player, 20],
        );
    };

    add_center_lake();
    map.progress(30);

    let add_harbors = || {
        for &position in &players.positions {
            let harbor_position = position + ((center - position) / 2.5).round();
            map.create_area(
                clump(1200, 0.5, 0.5, f64::INFINITY).at(harbor_position),
                (
                    layered(terrains![biome.shore, biome.water], &[2.0]),
                    raise(height_offset_harbor, 3),
                    mark(c.water),
                ),
                avoid![c.player, 15, c.hill, 1],
            );
        }
    };

    if map.size() >= 192.0 {
        add_harbors();
        map.progress(40);
    }

    let add_spines = || {
        let small_spines = map.size() <= 192.0;
        let spine_size = if small_spines { 0.02 } else { 0.5 };
        let spine_tapering = if small_spines { -0.1 } else { -1.4 };
        let height_offset_spine = if small_spines { 20.0 } else { 35.0 };
        let player_count = map.player_count();
        let mut spine_tile = biome.dirt;

        if biome.id == "generic/arctic" {
            spine_tile = biome.tier1_terrain;
        }

        if biome.id == "generic/alpine" || biome.id == "generic/savanna" {
            spine_tile = biome.tier2_terrain;
        }

        if biome.id == "generic/autumn" {
            spine_tile = biome.tier4_terrain;
        }

        let mut split = 1.0;
        if player_count <= 3 || map.size() >= 320.0 && player_count <= 4 {
            split = 2.0;
        }

        for i in times(player_count as f64 * split) {
            let tang = start_angle + (i as f64 + 0.5) * 2.0 * PI / (player_count as f64 * split);
            let start = around(center, map.tiles(0.12), tang);
            let end = around(center, map.tiles(0.4), tang);

            map.create_area(
                path(start, end, map.scale(14, spine_size), 0.6, 0.1, 0.4, spine_tapering, 0),
                (
                    layered(terrains![biome.cliff, spine_tile], &[3.0]),
                    raise(height_offset_spine, 3),
                    mark(c.spine),
                ),
                avoid![c.player, 5],
            );
        }

        scenery.add(&[element(
            plants,
            avoid![c.bluff, 2, c.forest, 2, c.mountain, 2, c.player, 12, c.water, 3] & stay![c.spine, 5],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::NORMAL],
        )]);

        scenery.add(&[element(
            props,
            avoid![c.forest, 2, c.player, 2, c.prop, 20, c.water, 3] & stay![c.spine, 8],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::SCARCE],
        )]);
    };

    add_spines();
    map.progress(50);

    scenery.add(&[element(
        fish,
        avoid![c.fish, 12, c.hill, 8, c.mountain, 8, c.player, 8, c.spine, 4] & stay![c.water, 7],
        size::ALL,
        mix::ALL,
        &[amount::TONS],
    )]);

    scenery.add_shuffled(&[
        element(
            hills,
            avoid![
                c.bluff, 5, c.hill, 15, c.mountain, 2, c.plateau, 5, c.player, 20, c.spine, 5, c.valley, 2, c.water, 2
            ],
            &[size::TINY, size::SMALL],
            mix::ALL,
            amount::ALL,
        ),
        element(
            mountains,
            avoid![
                c.bluff, 20, c.mountain, 25, c.plateau, 20, c.player, 20, c.spine, 20, c.valley, 10, c.water, 15
            ],
            &[size::SMALL],
            mix::ALL,
            amount::ALL,
        ),
        element(
            plateaus,
            avoid![
                c.bluff, 20, c.mountain, 25, c.plateau, 20, c.player, 40, c.spine, 20, c.valley, 10, c.water, 15
            ],
            &[size::SMALL],
            mix::ALL,
            amount::ALL,
        ),
        element(
            bluffs,
            avoid![
                c.bluff, 20, c.mountain, 25, c.plateau, 20, c.player, 40, c.spine, 20, c.valley, 10, c.water, 15
            ],
            &[size::NORMAL],
            mix::ALL,
            amount::ALL,
        )
        .on_height(height_land),
    ]);
    map.progress(60);

    scenery.add_shuffled(&[
        element(
            metal,
            avoid![
                c.berries, 5, c.bluff, 5, c.forest, 3, c.mountain, 2, c.plateau, 2, c.player, 30, c.rock, 10, c.spine, 5, c.metal, 20,
                c.water, 3
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::NORMAL, amount::MANY],
        ),
        element(
            stone,
            avoid![
                c.berries, 5, c.bluff, 5, c.forest, 3, c.mountain, 2, c.plateau, 2, c.player, 30, c.rock, 20, c.spine, 5, c.metal, 10,
                c.water, 3
            ],
            &[size::NORMAL],
            &[mix::SAME],
            &[amount::NORMAL, amount::MANY],
        ),
        element(
            forests,
            avoid![
                c.berries, 5, c.bluff, 5, c.forest, 8, c.metal, 3, c.mountain, 5, c.plateau, 5, c.player, 20, c.rock, 3, c.spine, 5,
                c.water, 2
            ],
            &[size::NORMAL],
            &[mix::SIMILAR],
            &[amount::MANY],
        ),
    ]);

    map.progress(70);

    scenery.add_shuffled(&[
        element(
            fruits,
            avoid![
                c.berries, 30, c.bluff, 5, c.forest, 5, c.metal, 10, c.mountain, 2, c.plateau, 2, c.player, 20, c.rock, 10, c.spine, 2,
                c.water, 3
            ],
            size::ALL,
            mix::ALL,
            amount::ALL,
        ),
        element(
            game,
            avoid![
                c.animals, 20, c.bluff, 5, c.forest, 2, c.metal, 2, c.mountain, 1, c.plateau, 2, c.player, 20, c.rock, 2, c.spine, 2,
                c.water, 3
            ],
            size::ALL,
            mix::ALL,
            amount::ALL,
        ),
        element(
            straggler_trees,
            avoid![
                c.berries, 5, c.bluff, 5, c.forest, 7, c.metal, 2, c.mountain, 1, c.plateau, 2, c.player, 12, c.rock, 2, c.spine, 2,
                c.water, 5
            ],
            size::ALL,
            mix::ALL,
            amount::ALL,
        ),
    ]);

    map.progress(80);

    scenery.add(&[
        element(
            patches,
            avoid![
                c.bluff, 2, c.dirt, 5, c.forest, 2, c.mountain, 2, c.plateau, 2, c.player, 12, c.spine, 5, c.water, 3
            ],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::NORMAL],
        ),
        element(
            plants,
            avoid![
                c.bluff, 2, c.forest, 2, c.mountain, 2, c.plateau, 2, c.player, 12, c.spine, 5, c.water, 3
            ],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::NORMAL],
        ),
    ]);

    map.progress(90);

    map.place_nomads(
        c.player,
        avoid![
            c.bluff, 4, c.water, 4, c.spine, 4, c.plateau, 4, c.forest, 1, c.metal, 4, c.rock, 4, c.mountain, 4, c.animals, 2
        ],
    );
}
