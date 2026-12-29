//! Loads every map and checks that all its objects exist.
use data::map::Map;
use data::templates::Templates;
use rayon::prelude::*;
use std::path::{Path, PathBuf};

fn collect(folder: &Path, maps: &mut Vec<PathBuf>) {
    for entry in std::fs::read_dir(folder).unwrap() {
        let path = entry.unwrap().path();
        if path.is_dir() {
            collect(&path, maps);
        } else if path.extension().is_some_and(|e| e == "pmp") {
            maps.push(path);
        }
    }
}

#[test]
fn every_map_loads() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../data");
    let names: std::collections::HashSet<String> = Templates::new(root.join("simulation/templates")).names().unwrap().into_iter().collect();
    let mut maps = Vec::new();
    collect(&root.join("maps"), &mut maps);
    assert!(maps.len() >= 140, "only {} maps", maps.len());
    let problems: Vec<String> = maps
        .par_iter()
        .filter(|path| !path.starts_with(root.join("maps/random"))) // only a shape of the ground, used by a map script
        .flat_map(|path| match Map::load(&path.with_extension("")) {
            Err(e) => vec![e.to_string()],
            Ok(map) => {
                let mut unknown: Vec<&str> = map.objects.iter().map(|o| o.template.as_str()).filter(|t| !t.starts_with("actor|") && !names.contains(t.rsplit('|').next().unwrap())).collect();
                unknown.sort_unstable();
                unknown.dedup();
                let mut problems: Vec<String> = unknown.iter().map(|t| format!("{}: unknown '{t}'", path.display())).collect();
                let expected = std::fs::read_to_string(path.with_extension("xml")).unwrap().matches("<Entity ").count();
                if map.objects.len() != expected {
                    problems.push(format!("{}: {} objects instead of {expected}", path.display(), map.objects.len()));
                }
                problems
            }
        })
        .collect();
    assert!(problems.is_empty(), "{} problems:\n{}", problems.len(), problems[..problems.len().min(30)].join("\n"));
    println!("{} maps are fine", maps.len());
}
