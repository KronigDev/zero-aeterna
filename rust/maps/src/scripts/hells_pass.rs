//! Hell's Pass: A narrow pass between steep mountains promotes tight, defensive combat.
use super::common::*;
use crate::scenery::*;

pub fn generate(map: &RandomMap) {
    let biome = map.biome();
    let height_land = 1.0;
    let height_barrier = 30.0;
    map.start(height_land, biome.main_terrain);

    let scenery = Scenery::new(map, biome.clone());
    let c = scenery.classes;

    let center = map.center();
    map.create_area(Everywhere, mark(c.land), ANYWHERE);
    map.progress(10);
    let teams_array = map.teams();
    let start_angle = map.random.angle();
    scenery.place_bases(
        &map.place_as("groupedLines", map.tiles(0.2), map.tiles(0.08), start_angle),
        Defence::None,
    );
    map.progress(20);

    let place_barriers = || {
        let mut spine_terrain = biome.dirt;

        if biome.id == "generic/arctic" {
            spine_terrain = biome.tier1_terrain;
        }

        if biome.id == "generic/alpine" || biome.id == "generic/savanna" {
            spine_terrain = biome.tier2_terrain;
        }

        if biome.id == "generic/autumn" {
            spine_terrain = biome.tier4_terrain;
        }

        let spine_count = if map.settings.nomad {
            map.random.whole(1, 4)
        } else {
            teams_array.len() as f64
        };

        for i in times(spine_count) {
            let mut m_size = 8.0;
            let mut m_waviness = 0.6;
            let mut m_offset = 0.5;
            let mut m_taper = -1.5;

            if spine_count > 3.0 || map.size() <= 192.0 {
                m_waviness = 0.2;
                m_offset = 0.2;
                m_taper = -1.0;
            }

            if spine_count >= 5.0 {
                m_size = 4.0;
                m_waviness = 0.2;
                m_offset = 0.2;
                m_taper = -0.7;
            }

            let angle = start_angle + (i as f64 + 0.5) * 2.0 * PI / spine_count;
            let start = around(center, map.tiles(0.075), angle);
            let end = around(center, map.tiles(0.42), angle);
            map.create_area(
                path(start, end, map.scale(14, m_size), m_waviness, 0.1, m_offset, m_taper, 0),
                (
                    layered(terrains![biome.cliff, spine_terrain], &[2.0]),
                    level(height_barrier, 2),
                    mark(c.spine),
                ),
                avoid![c.player, 5, c.base_resource, 5],
            );
        }

        scenery.add(&[element(
            plants,
            avoid![c.bluff, 2, c.forest, 2, c.mountain, 2, c.player, 12, c.water, 3] & stay![c.spine, 5],
            &[size::HUGE],
            &[mix::UNIQUE],
            &[amount::TONS],
        )]);

        scenery.add(&[element(
            props,
            avoid![c.forest, 2, c.player, 2, c.prop, 20, c.water, 3] & stay![c.spine, 8],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::SCARCE],
        )]);
    };

    place_barriers();
    map.progress(40);

    scenery.add_shuffled(&[
        element(
            bluffs,
            avoid![
                c.bluff, 20, c.hill, 5, c.mountain, 20, c.plateau, 20, c.player, 30, c.spine, 15, c.valley, 5, c.water, 7
            ],
            &[size::NORMAL, size::BIG],
            &[mix::VARIED],
            &[amount::FEW],
        )
        .on_height(height_land),
        element(
            hills,
            avoid![
                c.bluff, 5, c.hill, 15, c.mountain, 2, c.plateau, 5, c.player, 20, c.spine, 15, c.valley, 2, c.water, 2
            ],
            &[size::NORMAL, size::BIG],
            &[mix::VARIED],
            &[amount::FEW],
        ),
        element(
            lakes,
            avoid![
                c.bluff, 7, c.hill, 2, c.mountain, 15, c.plateau, 10, c.player, 20, c.spine, 15, c.valley, 10, c.water, 25
            ],
            &[size::BIG, size::HUGE],
            &[mix::VARIED, mix::UNIQUE],
            &[amount::FEW],
        ),
    ]);
    map.progress(50);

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
    map.progress(60);

    scenery.add_shuffled(&[
        element(
            metal,
            avoid![
                c.berries, 5, c.bluff, 5, c.forest, 3, c.mountain, 2, c.plateau, 2, c.player, 30, c.rock, 10, c.metal, 20, c.spine, 5,
                c.water, 3
            ],
            &[size::NORMAL],
            &[mix::SAME],
            amount::ALL,
        ),
        element(
            stone,
            avoid![
                c.berries, 5, c.bluff, 5, c.forest, 3, c.mountain, 2, c.plateau, 2, c.player, 30, c.rock, 20, c.metal, 10, c.spine, 5,
                c.water, 3
            ],
            &[size::NORMAL],
            &[mix::SAME],
            amount::ALL,
        ),
        element(
            forests,
            avoid![
                c.berries, 5, c.bluff, 5, c.forest, 18, c.metal, 3, c.mountain, 5, c.plateau, 5, c.player, 20, c.rock, 3, c.spine, 5,
                c.water, 2
            ],
            size::ALL,
            mix::ALL,
            &[amount::FEW, amount::NORMAL, amount::MANY, amount::TONS],
        ),
    ]);
    map.progress(80);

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
    map.progress(90);

    map.place_nomads(
        c.player,
        avoid![
            c.bluff, 4, c.water, 4, c.spine, 4, c.plateau, 4, c.forest, 1, c.metal, 4, c.rock, 4, c.mountain, 4, c.animals, 2
        ],
    );
}
