//! Creates the random maps. Every map has a script in `scripts`, everything else is what they are made with.
pub mod area;
pub mod base;
pub mod biome;
pub mod class;
pub mod constraint;
pub mod create;
pub mod environment;
pub mod gaia;
pub mod group;
pub mod heights;
pub mod landscape;
pub mod map;
mod mask;
pub mod noise;
pub mod painter;
pub mod picture;
pub mod placer;
pub mod players;
pub mod random;
pub mod scenery;
pub mod scripts;
pub mod settings;
pub mod terrain;
pub mod vector;
pub mod walls;
pub mod wilderness;

use map::RandomMap;
use settings::Settings;
use std::path::Path;

/// Everything that decides how a map looks. The same request always gives the same map.
#[derive(Clone, Debug)]
pub struct Request {
    /// Name of a script such as `mainland`.
    pub script: String,
    /// Tiles per side: 128 for tiny maps to 512 for giant ones.
    pub size: usize,
    pub seed: u32,
    /// Settings of the match with the names that map files use: `PlayerData`, `Biome`, `PlayerPlacement`, `Landscape`, `Daytime`, `Nomad`,
    /// `CircularMap` and so on. Whatever is missing or `random` is chosen here.
    pub settings: serde_json::Value,
}

/// Create a map. `root` is the folder with `maps` and `simulation`; `progress` hears about every step with the percentage that is done.
pub fn generate(root: &Path, request: &Request, progress: &(dyn Fn(u8, &str) + Sync)) -> Result<data::map::Map, String> {
    let (_, script) = scripts::SCRIPTS
        .iter()
        .find(|(name, _)| *name == request.script)
        .ok_or_else(|| format!("there is no random map '{}'", request.script))?;
    let path = root.join("maps/random").join(format!("{}.json", request.script));
    let text = std::fs::read_to_string(&path).map_err(|e| format!("{}: {e}", path.display()))?;
    let description: serde_json::Value = serde_json::from_str(&text).map_err(|e| format!("{}: {e}", path.display()))?;
    let civs = settings::civs(root)?;
    let (settings, all) = Settings::new(root, &description["settings"], request, &civs)?;
    let attempt = |number: u32| {
        // Far away from the seeds that other matches are likely to have.
        let seed = request.seed.wrapping_add(number.wrapping_mul(0x9e37_79b9));
        let map = RandomMap::new(root, request.size, seed, settings.clone(), &civs, progress);
        script(&map);
        map.finish(&all)
    };
    // It happens very rarely that there is no room for all players.
    const ATTEMPTS: u32 = 5;
    (1..ATTEMPTS).fold(attempt(0), |result, number| result.or_else(|_| attempt(number)))
}

/// Names of all random maps.
pub fn scripts() -> impl Iterator<Item = &'static str> {
    scripts::SCRIPTS.iter().map(|(name, _)| *name)
}
