//! Pictures of maps for the menus.
//!
//! `cargo run --release -p maps --bin preview -- all` writes those of all maps into the folder of the game.
//! `… -- random/mainland out.png [tiles] [players] [seed] [settings as JSON]` or `… -- skirmishes/gaza_4p out.png` writes a single one.
use data::map::Map;
use maps::picture::Studio;
use serde_json::{Value, json};
use std::path::{Path, PathBuf};

const SIDE: usize = 512;

/// In an order in which neighbours look different.
const GENERIC_BIOMES: [&str; 10] = [
    "generic/temperate", "generic/sahara", "generic/arctic", "generic/aegean", "generic/autumn", "generic/savanna", "generic/india",
    "generic/alpine", "generic/nubia", "generic/steppe",
];

fn folder(path: &str) -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR")).join("../..").join(path)
}

/// Settings of a match in which every player has another people and nobody has allies.
fn settings(players: usize) -> Value {
    const PEOPLES: [&str; 8] = ["athen", "rome", "gaul", "maur", "kush", "pers", "han", "iber"];
    let own = |i: usize| json!({ "Civ": PEOPLES[i % 8], "Team": -1 });
    let all: Vec<Value> = std::iter::once(Value::Null).chain((0..players).map(own)).collect();
    json!({ "PlayerData": all })
}

/// The map that is meant by a name such as `random/mainland` or `skirmishes/gaza_4p`.
fn load(name: &str, size: usize, seed: u32, settings: Value) -> Result<Map, String> {
    match name.strip_prefix("random/") {
        Some(script) => maps::generate(
            &folder("data"),
            &maps::Request {
                script: script.to_owned(),
                size,
                seed,
                settings,
            },
            &|_, _| {},
        ),
        None => Map::load(&folder("data/maps").join(name)).map_err(|e| e.to_string()),
    }
}

fn save(path: &Path, pixels: &[u8]) -> Result<(), String> {
    let error = |e: String| format!("{}: {e}", path.display());
    std::fs::create_dir_all(path.parent().expect("a folder")).map_err(|e| error(e.to_string()))?;
    let file = std::fs::File::create(path).map_err(|e| error(e.to_string()))?;
    let mut encoder = png::Encoder::new(std::io::BufWriter::new(file), SIDE as u32, SIDE as u32);
    encoder.set_color(png::ColorType::Rgba);
    encoder.set_compression(png::Compression::High);
    encoder
        .write_header()
        .and_then(|mut writer| writer.write_image_data(pixels))
        .map_err(|e| error(e.to_string()))
}

/// Pictures of a random map with their settings and seeds: its own and one for each choice that has a picture. `number` is that of the map,
/// so that not all maps with a free choice have the same biome.
fn pictures(script: &str, number: u32) -> Result<Vec<(String, Value, u32)>, String> {
    let path = folder("data/maps/random").join(format!("{script}.json"));
    let text = std::fs::read_to_string(&path).map_err(|e| format!("{}: {e}", path.display()))?;
    let about: Value = serde_json::from_str(&text).map_err(|e| format!("{}: {e}", path.display()))?;
    let mut found = vec![(script.to_owned(), json!({}), number)];
    let list = |value: &Value| value.as_array().cloned().unwrap_or_default();
    let landscapes = list(&about["settings"]["Landscapes"])
        .iter()
        .flat_map(|group| list(&group["Items"]))
        .collect();
    for (key, choices) in [("Daytime", list(&about["settings"]["Daytime"])), ("Landscape", landscapes)] {
        for (i, choice) in choices.iter().enumerate() {
            let name = choice["Preview"].as_str().unwrap_or(script).trim_end_matches(".png");
            // The same place at another time of the day, but another place and biome for every landscape.
            let mut settings = json!({ key: choice["Id"] });
            let mut seed = number;
            if key == "Landscape" {
                settings["Biome"] = GENERIC_BIOMES[i % GENERIC_BIOMES.len()].into();
                seed += i as u32;
            }
            found.push((name.to_owned(), settings, seed));
        }
    }
    Ok(found)
}

/// One quarter of each picture with bright lines between them.
fn quarters(pictures: [&[u8]; 4]) -> Vec<u8> {
    let middle = SIDE / 2;
    let pixel = |i: usize| {
        let (row, column) = (i / SIDE, i % SIDE);
        let source = pictures[usize::from(row >= middle) * 2 + usize::from(column >= middle)];
        let is_line = row.abs_diff(middle) < 2 || column.abs_diff(middle) < 2;
        let own = &source[i * 4..][..4];
        if is_line {
            [236, 226, 200, own[3]]
        } else {
            [own[0], own[1], own[2], own[3]]
        }
    };
    (0..SIDE * SIDE).flat_map(pixel).collect()
}

/// Names of all maps with a folder that are not made by a script.
fn made_by_hand() -> Result<Vec<String>, String> {
    let mut names = Vec::new();
    for kind in ["scenarios", "skirmishes", "tutorials"] {
        for file in std::fs::read_dir(folder("data/maps").join(kind)).map_err(|e| e.to_string())? {
            let name = file.map_err(|e| e.to_string())?.file_name().to_string_lossy().into_owned();
            names.extend(name.strip_suffix(".pmp").map(|name| format!("{kind}/{name}")));
        }
    }
    names.sort();
    Ok(names)
}

fn all(studio: &Studio) -> Result<(), String> {
    const TILES: usize = 256;
    const PLAYERS: usize = 4;
    let target = |name: &str| folder("game/art/ui/maps").join(format!("{name}.png"));
    for (script, number) in maps::scripts().zip(1..) {
        let mut landscapes = Vec::new();
        for (name, choice, seed) in pictures(script, number)? {
            let mut settings = settings(PLAYERS);
            settings
                .as_object_mut()
                .expect("an object")
                .extend(choice.as_object().cloned().unwrap_or_default());
            let map = load(&format!("random/{script}"), TILES, seed, settings).map_err(|e| format!("{script}: {e}"))?;
            let picture = studio.picture(&map, SIDE);
            save(&target(&format!("random/{name}")), &picture)?;
            println!("random/{name}");
            if choice["Landscape"].is_string() {
                landscapes.push(picture);
            }
        }
        // Nobody knows which landscape it will be.
        if let [first, .., last] = landscapes.as_slice() {
            let middle = landscapes.len() / 2;
            save(
                &target(&format!("random/{script}")),
                &quarters([first, &landscapes[middle], &landscapes[middle / 2], last]),
            )?;
        }
    }
    for name in made_by_hand()? {
        save(&target(&name), &studio.picture(&load(&name, 0, 0, Value::Null)?, SIDE))?;
        println!("{name}");
    }
    Ok(())
}

fn main() -> Result<(), String> {
    let studio = Studio::new(&folder("data"), &folder("game/world/ground"))?;
    let words: Vec<String> = std::env::args().skip(1).collect();
    match words.as_slice() {
        [word] if word == "all" => all(&studio),
        [name, target, more @ ..] => {
            let number = |i: usize, usual: usize| more.get(i).map_or(Ok(usual), |t| t.parse()).map_err(|e| e.to_string());
            let mut chosen = settings(number(1, 4)?);
            if let Some(text) = more.get(3) {
                let own: serde_json::Map<String, Value> = serde_json::from_str(text).map_err(|e| e.to_string())?;
                chosen.as_object_mut().expect("an object").extend(own);
            }
            save(
                Path::new(target),
                &studio.picture(&load(name, number(0, 256)?, number(2, 1)? as u32, chosen)?, SIDE),
            )
        }
        _ => Err("which map? See the beginning of this file".to_owned()),
    }
}
