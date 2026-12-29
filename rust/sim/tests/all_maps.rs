//! Every map of the original can be played.
use data::map::Map;
use rayon::prelude::*;
use sim::setup::{Settings, start};
use sim::world::GAIA;
use std::path::{Path, PathBuf};
use std::time::Instant;

fn maps() -> Vec<PathBuf> {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../data/maps");
    let mut maps: Vec<PathBuf> = ["scenarios", "skirmishes", "tutorials"].iter().flat_map(|f| std::fs::read_dir(root.join(f)).unwrap()).map(|e| e.unwrap().path()).filter(|p| p.extension().is_some_and(|e| e == "xml") && p.with_extension("pmp").exists()).collect();
    maps.sort();
    maps
}

#[test]
fn all_maps_start_and_run() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../data/simulation");
    let maps = maps();
    let results: Vec<(String, Result<String, String>)> = maps.par_iter().map(|path| {
        let name = path.file_stem().unwrap().to_string_lossy().into_owned();
        let result = std::panic::catch_unwind(|| -> Result<String, String> {
            let clock = Instant::now();
            let map = Map::load(&path.with_extension("")).map_err(|e| e.to_string())?;
            let settings = Settings::read(&map.settings)?;
            let mut game = start(&root, &map, &settings)?;
            let load = clock.elapsed();
            let world = &mut game.world;
            let count = world.objects.iter().flatten().count();
            let clock = Instant::now();
            (0..25).for_each(|_| world.step());
            let turn = clock.elapsed() / 25;
            let own: Vec<usize> = (1..world.players.len() as u8).map(|p| world.objects.iter().flatten().filter(|o| o.owner == p && p != GAIA).count()).collect();
            if !game.problems.is_empty() {
                return Err(format!("{} problems, first: {}", game.problems.len(), game.problems[0]));
            }
            Ok(format!("{count} objects, {own:?}, loaded in {load:.1?}, turn {turn:.1?}"))
        });
        (name, result.unwrap_or_else(|_| Err("panic".to_owned())))
    }).collect();
    let mut bad = 0;
    for (name, result) in &results {
        match result {
            Ok(text) => println!("{name}: {text}"),
            Err(text) => {
                bad += 1;
                println!("BAD {name}: {text}");
            }
        }
    }
    println!("{} maps", results.len());
    assert_eq!(bad, 0);
}
