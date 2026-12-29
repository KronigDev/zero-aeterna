//! Empire: A neighboring province has pledged allegiance to your rule.
use super::common::*;
use crate::scenery::*;

pub fn generate(map: &RandomMap) {
    let biome = map.biome();
    map.start(2, biome.main_terrain);

    let scenery = Scenery::new(map, biome.clone());
    let c = scenery.classes;

    map.create_area(Everywhere, mark(c.land), ANYWHERE);
    map.progress(10);
    let teams_array = map.teams();
    let start_angle = map.random.angle();
    scenery.place_bases(
        &map.place_as("stronghold", map.tiles(0.37), map.tiles(0.04), start_angle),
        Defence::None,
    );
    map.progress(20);

    // Change the starting angle and add the players again
    let mut rotation = PI;

    if teams_array.len() == 2 {
        rotation = PI / 2.0;
    }

    if teams_array.len() == 4 {
        rotation = 5.0 / 4.0 * PI;
    }

    scenery.place_bases(
        &map.place_as("stronghold", map.tiles(0.15), map.tiles(0.04), start_angle + rotation),
        Defence::None,
    );
    map.progress(40);

    scenery.add_shuffled(&[
        element(
            hills,
            avoid![
                c.bluff, 5, c.hill, 15, c.mountain, 2, c.plateau, 5, c.player, 20, c.valley, 2, c.water, 2
            ],
            size::ALL,
            mix::ALL,
            &[amount::TONS],
        ),
        element(
            mountains,
            avoid![c.bluff, 20, c.mountain, 25, c.plateau, 20, c.player, 20, c.valley, 10, c.water, 15],
            &[size::HUGE],
            &[mix::SAME, mix::SIMILAR],
            &[amount::TONS],
        ),
        element(
            plateaus,
            avoid![c.bluff, 20, c.mountain, 25, c.plateau, 20, c.player, 40, c.valley, 10, c.water, 15],
            &[size::HUGE],
            &[mix::SAME, mix::SIMILAR],
            &[amount::TONS],
        ),
    ]);
    map.progress(50);

    scenery.add(&[
        element(
            patches,
            avoid![
                c.bluff, 2, c.dirt, 5, c.forest, 2, c.mountain, 2, c.plateau, 2, c.player, 12, c.water, 3
            ],
            &[size::NORMAL],
            &[mix::NORMAL],
            &[amount::NORMAL],
        ),
        element(
            plants,
            avoid![c.bluff, 2, c.forest, 2, c.mountain, 2, c.plateau, 2, c.player, 12, c.water, 3],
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
                c.berries, 5, c.bluff, 5, c.forest, 3, c.mountain, 2, c.player, 30, c.rock, 10, c.metal, 20, c.plateau, 2, c.water, 3
            ],
            &[size::NORMAL],
            &[mix::SAME],
            amount::ALL,
        ),
        element(
            stone,
            avoid![
                c.berries, 5, c.bluff, 5, c.forest, 3, c.mountain, 2, c.player, 30, c.rock, 20, c.metal, 10, c.plateau, 2, c.water, 3
            ],
            &[size::NORMAL],
            &[mix::SAME],
            amount::ALL,
        ),
        element(
            forests,
            avoid![
                c.berries, 5, c.bluff, 5, c.forest, 18, c.metal, 3, c.mountain, 5, c.plateau, 2, c.player, 20, c.rock, 3, c.water, 2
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
                c.berries, 30, c.bluff, 5, c.forest, 5, c.metal, 10, c.mountain, 2, c.plateau, 2, c.player, 20, c.rock, 10, c.water, 3
            ],
            size::ALL,
            mix::ALL,
            amount::ALL,
        ),
        element(
            game,
            avoid![
                c.animals, 20, c.bluff, 5, c.forest, 2, c.metal, 2, c.mountain, 1, c.plateau, 2, c.player, 20, c.rock, 2, c.water, 3
            ],
            size::ALL,
            mix::ALL,
            amount::ALL,
        ),
        element(
            straggler_trees,
            avoid![
                c.berries, 5, c.bluff, 5, c.forest, 7, c.metal, 2, c.mountain, 1, c.plateau, 2, c.player, 12, c.rock, 2, c.water, 5
            ],
            size::ALL,
            mix::ALL,
            amount::ALL,
        ),
    ]);
    map.progress(90);

    map.place_nomads(
        c.player,
        avoid![c.plateau, 4, c.forest, 1, c.metal, 4, c.rock, 4, c.mountain, 4, c.animals, 2],
    );
}
