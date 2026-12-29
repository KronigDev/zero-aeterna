//! Pictures of maps as seen from above, for the menus.
use data::map::{Map, Object, TILE};
use data::templates::Templates;
use rayon::prelude::*;
use serde_json::Value;
use std::collections::BTreeMap;
use std::path::Path;

/// Red, green and blue without gamma.
type Colour = [f32; 3];

/// Everything is painted this many times larger and scaled down in the end.
const FINER: usize = 2;
/// Towards the sun: east, up and north.
const SUN: [f32; 3] = [-0.52, 0.66, 0.54];

fn mix(a: Colour, b: Colour, share: f32) -> Colour {
    std::array::from_fn(|i| a[i] + (b[i] - a[i]) * share)
}

fn scaled(colour: Colour, factor: f32) -> Colour {
    colour.map(|c| c * factor)
}

fn times(a: Colour, b: Colour) -> Colour {
    std::array::from_fn(|i| a[i] * b[i])
}

/// From a colour as it is on screens.
fn linear(colour: Colour) -> Colour {
    colour.map(|c| libm::powf(c, 2.2))
}

/// Any number from zero to one that is always the same for the same two.
fn chance(x: i32, y: i32) -> f32 {
    let mixed = (x.wrapping_mul(374_761_393) ^ y.wrapping_mul(668_265_263)).wrapping_mul(1_274_126_177);
    ((mixed ^ mixed >> 15) & 0xffff) as f32 / 65535.0
}

/// Soft random spots, from zero to one.
fn spots(x: f32, y: f32) -> f32 {
    let (left, bottom) = (x.floor(), y.floor());
    let ease = |t: f32| t * t * (3.0 - 2.0 * t);
    let (sx, sy) = (ease(x - left), ease(y - bottom));
    let at = |dx: i32, dy: i32| chance(left as i32 + dx, bottom as i32 + dy);
    let (low, high) = (at(0, 0) + (at(1, 0) - at(0, 0)) * sx, at(0, 1) + (at(1, 1) - at(0, 1)) * sx);
    low + (high - low) * sy
}

/// What is needed for the pictures of all maps.
pub struct Studio {
    /// Colours of the grounds by their names.
    grounds: BTreeMap<String, Colour>,
    players: Vec<Colour>,
    templates: Templates,
}

fn read(path: &Path) -> Result<Value, String> {
    let text = std::fs::read_to_string(path).map_err(|e| format!("{}: {e}", path.display()))?;
    serde_json::from_str(&text).map_err(|e| format!("{}: {e}", path.display()))
}

impl Studio {
    /// `root` is the folder with `maps` and `simulation`, `grounds` the one with the grounds of the game.
    pub fn new(root: &Path, grounds: &Path) -> Result<Self, String> {
        let colour = |list: &Value, first: usize| std::array::from_fn(|i| list[first + i].as_f64().unwrap_or(1.0) as f32);
        let kinds = read(&grounds.join("means.json"))?;
        let tints: BTreeMap<String, Value> = serde_json::from_value(read(&grounds.join("grounds.json"))?).map_err(|e| e.to_string())?;
        let of_kind = |ground: &Value| times(colour(&kinds[ground[0].as_u64().unwrap_or(0) as usize], 0), colour(ground, 1));
        let defaults = read(&root.join("simulation/data/settings/player_defaults.json"))?;
        let players = defaults["PlayerData"].as_array().into_iter().flatten();
        let own = |player: &Value| linear(["r", "g", "b"].map(|part| player["Color"][part].as_f64().unwrap_or(255.0) as f32 / 255.0));
        Ok(Self {
            grounds: tints.iter().map(|(name, ground)| (name.clone(), of_kind(ground))).collect(),
            players: players.map(own).collect(),
            templates: Templates::new(root.join("simulation/templates")),
        })
    }

    /// Red, green, blue and opacity of every pixel, beginning in the north-west. There is nothing around round maps.
    pub fn picture(&self, map: &Map, side: usize) -> Vec<u8> {
        let mut canvas = Canvas::new(side * FINER, (map.size * TILE as usize) as f32);
        Land::new(self, map).paint(&mut canvas);
        self.draw_objects(map, &mut canvas);
        let is_round = serde_json::from_str::<Value>(&map.settings).is_ok_and(|s| s["CircularMap"] == true);
        canvas.finished(is_round)
    }
}

/// A square picture of the whole map.
struct Canvas {
    side: usize,
    /// Pixels per game unit.
    scale: f32,
    pixels: Vec<Colour>,
}

impl Canvas {
    fn new(side: usize, units: f32) -> Self {
        Self {
            side,
            scale: side as f32 / units,
            pixels: vec![[0.0; 3]; side * side],
        }
    }

    /// Column and row of a place.
    fn place(&self, object: &Object) -> (f32, f32) {
        let unit = |v: i32| v as f32 / 65536.0 * self.scale;
        (unit(object.x), self.side as f32 - unit(object.z))
    }

    /// Paints over the pixels up to `reach` around a place. `cover` tells the colour and opacity for the distance to it.
    fn stamp(&mut self, (x, y): (f32, f32), reach: f32, cover: impl Fn(f32, f32) -> (Colour, f32)) {
        let range = |middle: f32| (middle - reach).max(0.0) as usize..((middle + reach).max(0.0) as usize + 1).min(self.side);
        for row in range(y) {
            for column in range(x) {
                let (colour, opacity) = cover(column as f32 + 0.5 - x, row as f32 + 0.5 - y);
                if opacity > 0.0 {
                    let pixel = &mut self.pixels[row * self.side + column];
                    *pixel = mix(*pixel, colour, opacity.min(1.0));
                }
            }
        }
    }

    /// A flat round spot with a soft border.
    fn spot(&mut self, place: (f32, f32), radius: f32, colour: Colour, opacity: f32) {
        self.stamp(place, radius + 1.0, |dx, dy| {
            (colour, (radius + 0.5 - dx.hypot(dy)).clamp(0.0, 1.0) * opacity)
        });
    }

    /// A round thing that is lit from one side.
    fn ball(&mut self, place: (f32, f32), radius: f32, colour: Colour) {
        self.stamp(place, radius + 1.0, |dx, dy| {
            let light = 0.78 - 0.55 * (dx * -SUN[0] + dy * SUN[2]) / radius;
            (scaled(colour, light.clamp(0.3, 1.4)), (radius + 0.5 - dx.hypot(dy)).clamp(0.0, 1.0))
        });
    }

    /// A turned rectangle whose roof slopes down to two sides.
    fn roof(&mut self, place: (f32, f32), (width, depth): (f32, f32), angle: f32, colour: Colour) {
        let (sin, cos) = (libm::sinf(angle), libm::cosf(angle));
        let half = (width / 2.0, depth / 2.0);
        self.stamp(place, half.0.hypot(half.1) + 1.0, |dx, dy| {
            let (across, along) = (dx * cos - dy * sin, dx * sin + dy * cos);
            let inside = (half.0 + 0.5 - across.abs()).min(half.1 + 0.5 - along.abs()).clamp(0.0, 1.0);
            // The sun is in the north-west: which of both halves looks there?
            let towards = across.signum() * (cos * SUN[0] + sin * SUN[2]);
            (scaled(colour, 1.0 + 0.45 * towards), inside)
        });
    }

    fn finished(&self, is_round: bool) -> Vec<u8> {
        let side = self.side / FINER;
        let middle = side as f32 / 2.0;
        let pixel = |i: usize| {
            let (row, column) = (i / side, i % side);
            let fine = (0..FINER * FINER).map(|j| self.pixels[(row * FINER + j / FINER) * self.side + column * FINER + j % FINER]);
            let colour = scaled(
                fine.fold([0.0; 3], |sum, c| std::array::from_fn(|i| sum[i] + c[i])),
                1.0 / (FINER * FINER) as f32,
            );
            // Round maps fade out a little.
            let inside = if is_round {
                middle - (row as f32 + 0.5 - middle).hypot(column as f32 + 0.5 - middle)
            } else {
                f32::INFINITY
            };
            let rim = 0.35 + 0.65 * (inside / 7.0).clamp(0.0, 1.0);
            let shown = colour.map(|c| {
                let bright = c * 1.55 * rim;
                // Bright places lose their contrast before they are only white.
                let tamed = bright * (1.0 + bright * 0.22) / (1.0 + bright);
                let plain = libm::powf(tamed * 1.32, 1.0 / 2.2).min(1.0);
                // A little more contrast.
                ((plain + (plain * plain * (3.0 - 2.0 * plain) - plain) * 0.4) * 255.0) as u8
            });
            [shown[0], shown[1], shown[2], (inside.clamp(0.0, 1.0) * 255.0) as u8]
        };
        (0..side * side).into_par_iter().flat_map_iter(pixel).collect()
    }
}

struct Water {
    height: f32,
    shallow: Colour,
    deep: Colour,
    /// Units until the ground can no longer be seen.
    clearness: f32,
    glows: bool,
}

impl Water {
    fn new(map: &Map) -> Option<Self> {
        let number = |path: &str| {
            map.environment
                .text_at(&format!("Water/WaterBody/{path}"))
                .and_then(|t| t.trim().parse::<f32>().ok())
        };
        let colour =
            |name: &str, default: Colour| std::array::from_fn(|i| number(&format!("{name}/@{}", ["r", "g", "b"][i])).unwrap_or(default[i]));
        let height = number("Height")?;
        if map.environment.text_at("Water/WaterBody/Type").is_some_and(|t| t.trim() == "lava") {
            return Some(Self {
                height,
                shallow: [1.0, 0.34, 0.03],
                deep: [0.75, 0.08, 0.01],
                clearness: 0.6,
                glows: true,
            });
        }
        // The colours of the maps are made for water that mirrors the sky.
        Some(Self {
            height,
            shallow: linear(mix(colour("Tint", [0.3, 0.5, 0.5]), [0.2, 0.52, 0.52], 0.55)),
            deep: linear(mix(colour("Color", [0.1, 0.25, 0.4]), [0.06, 0.24, 0.38], 0.6)),
            clearness: 5.0 - 3.6 * number("Murkiness").unwrap_or(0.4).clamp(0.0, 1.0),
            glows: false,
        })
    }

    /// Colour of the water that is so deep, over lit ground.
    fn over(&self, ground: Colour, depth: f32, light: Colour, place: (f32, f32)) -> Colour {
        let deepness = 1.0 - libm::expf(-depth / 9.0);
        let waves = 0.93 + 0.14 * spots(place.0 * 0.11, place.1 * 0.17);
        let water = scaled(mix(self.shallow, self.deep, deepness), waves);
        let water = if self.glows {
            water
        } else {
            times(water, mix([1.0; 3], light, 0.7))
        };
        mix(ground, water, 1.0 - 0.75 * libm::expf(-depth / self.clearness))
    }
}

/// The ground with its light and the water.
struct Land<'a> {
    map: &'a Map,
    /// One colour per texture.
    colours: Vec<Colour>,
    /// Heights that are evened out over some tiles: whatever is far below is dark.
    even: Vec<f32>,
    sun: Colour,
    sky: Colour,
    water: Option<Water>,
}

impl<'a> Land<'a> {
    fn new(studio: &Studio, map: &'a Map) -> Self {
        let colour = |name: &str, default: f32| {
            let part = |part: &str| {
                map.environment
                    .text_at(&format!("{name}/@{part}"))
                    .and_then(|t| t.trim().parse().ok())
                    .unwrap_or(default)
            };
            [part("r"), part("g"), part("b")]
        };
        let brightness = |c: Colour| 0.3 * c[0] + 0.5 * c[1] + 0.2 * c[2];
        let (sun, sky) = (colour("SunColor", 0.8), colour("AmbientColor", 0.5));
        let elevation = map
            .environment
            .text_at("SunElevation/@angle")
            .and_then(|t| t.trim().parse().ok())
            .unwrap_or(0.6);
        // Nights are darker than days, but not so dark that nothing can be seen.
        let exposure = (brightness(sun) * libm::sinf(elevation) * 1.2 + brightness(sky)).clamp(0.4, 1.05);
        let pale = |c: Colour| mix(scaled(c, 1.0 / brightness(c).max(0.01)), [1.0; 3], 0.35);
        Self {
            map,
            colours: map
                .textures
                .iter()
                .map(|t| studio.grounds.get(t).copied().unwrap_or([0.3; 3]))
                .collect(),
            even: evened(map),
            sun: scaled(pale(sun), 0.95 * exposure),
            sky: scaled(pale(sky), 0.42 * exposure),
            water: Water::new(map),
        }
    }

    fn paint(&self, canvas: &mut Canvas) {
        let (side, scale) = (canvas.side, canvas.scale);
        canvas.pixels.par_chunks_mut(side).enumerate().for_each(|(row, pixels)| {
            for (column, pixel) in pixels.iter_mut().enumerate() {
                *pixel = self.pixel((column as f32 + 0.5) / scale, (side as f32 - row as f32 - 0.5) / scale);
            }
        });
    }

    fn pixel(&self, x: f32, z: f32) -> Colour {
        let height = self.map.height_at(x, z);
        let light = self.light(x, z, height);
        let ground = times(self.ground(x, z), light);
        match &self.water {
            Some(water) if water.height > height => water.over(ground, water.height - height, light, (x, z)),
            // Wet ground along the water is darker.
            Some(water) if !water.glows => scaled(ground, 0.75 + 0.25 * ((height - water.height) / 1.2).min(1.0)),
            _ => ground,
        }
    }

    /// Colour of the ground without light. Borders between textures are uneven and everything has light and dark spots.
    fn ground(&self, x: f32, z: f32) -> Colour {
        let tile = TILE as f32;
        let shift = |seed: f32| (spots(x * 0.33 + seed, z * 0.33) - 0.5) * 1.3;
        let (across, along) = (x / tile - 0.5 + shift(0.0), z / tile - 0.5 + shift(97.0));
        let (left, bottom) = (across.floor(), along.floor());
        let last = self.map.size as f32 - 1.0;
        let at = |dx: f32, dz: f32| {
            let (x, z) = ((left + dx).clamp(0.0, last) as usize, (bottom + dz).clamp(0.0, last) as usize);
            self.colours[usize::from(self.map.tiles[z * self.map.size + x])]
        };
        let (sx, sz) = (across - left, along - bottom);
        let colour = mix(mix(at(0.0, 0.0), at(1.0, 0.0), sx), mix(at(0.0, 1.0), at(1.0, 1.0), sx), sz);
        scaled(
            colour,
            0.8 + 0.22 * spots(x * 0.021, z * 0.021) + 0.16 * spots(x * 0.13, z * 0.13) + 0.1 * spots(x * 0.6, z * 0.6),
        )
    }

    fn light(&self, x: f32, z: f32, height: f32) -> Colour {
        const STEEPER: f32 = 1.35;
        let reach = TILE as f32 * 0.6;
        let slope = |dx: f32, dz: f32| (self.map.height_at(x + dx, z + dz) - self.map.height_at(x - dx, z - dz)) / (2.0 * reach) * STEEPER;
        let (east, north) = (slope(reach, 0.0), slope(0.0, reach));
        let facing = ((SUN[1] - east * SUN[0] - north * SUN[2]) / (1.0 + east * east + north * north).sqrt()).max(0.0) / SUN[1];
        let hidden = height - self.even[(z as usize / TILE as usize) * (self.map.size + 1) + x as usize / TILE as usize];
        let open = (1.0 + hidden * 0.025).clamp(0.62, 1.12);
        let sun = facing.min(1.5) * self.shade(x, z, height);
        std::array::from_fn(|i| (self.sun[i] * sun + self.sky[i] * 1.6) * open * 0.62)
    }

    /// How much of the sun gets past the hills: one for all of it.
    fn shade(&self, x: f32, z: f32, height: f32) -> f32 {
        let flat = SUN[0].hypot(SUN[2]);
        let covered = (1..=12).map(|step| {
            let way = step as f32 * TILE as f32 * 0.9;
            let line = height + way * SUN[1] / flat;
            self.map.height_at(x + SUN[0] / flat * way, z + SUN[2] / flat * way) - line
        });
        1.0 - 0.7 * (covered.fold(0.0, f32::max) / 2.5).min(1.0)
    }
}

/// Average heights over some tiles in every direction.
fn evened(map: &Map) -> Vec<f32> {
    const REACH: usize = 6;
    let side = map.size + 1;
    let along = |source: &[f32]| -> Vec<f32> {
        // Every row becomes a column, so doing it twice evens out both directions.
        let mean = |i: usize| {
            let (row, column) = (i % side, i / side);
            let range = column.saturating_sub(REACH)..(column + REACH + 1).min(side);
            let count = range.len() as f32;
            range.map(|c| source[row * side + c]).sum::<f32>() / count
        };
        (0..side * side).into_par_iter().map(mean).collect()
    };
    let heights: Vec<f32> = (0..side * side).map(|i| map.height(i % side, i / side)).collect();
    along(&along(&heights))
}

/// Colour and radius in units of a tree or bush.
fn crown(name: &str) -> (Colour, f32) {
    let has = |parts: &[&str]| parts.iter().any(|p| name.contains(p));
    let small = if has(&["bush", "fruit", "sapling"]) { 0.6 } else { 1.0 };
    let (colour, radius) = if has(&["dead"]) {
        ([0.2, 0.17, 0.13], 3.2)
    } else if has(&["winter"]) {
        ([0.42, 0.47, 0.5], 4.4)
    } else if has(&["_aut"]) {
        ([0.42, 0.2, 0.045], 5.0)
    } else if has(&["cherry"]) {
        ([0.6, 0.32, 0.36], 5.0)
    } else if has(&["pine", "fir", "cedar", "cypress", "juniper", "pine_w"]) {
        ([0.045, 0.1, 0.045], 4.2)
    } else if has(&["palm", "bamboo"]) {
        ([0.13, 0.2, 0.05], 4.2)
    } else if has(&["olive", "acacia", "tamarix", "carob"]) {
        ([0.15, 0.19, 0.08], 4.8)
    } else if has(&["baobab", "banyan", "rainforest", "strangler"]) {
        ([0.08, 0.16, 0.035], 6.5)
    } else {
        ([0.08, 0.17, 0.035], 5.0)
    };
    (colour, radius * small)
}

impl Studio {
    fn draw_objects(&self, map: &Map, canvas: &mut Canvas) {
        let scale = canvas.scale;
        let size = |units: f32, least: f32| (units * scale).max(least * FINER as f32);
        let mut centers = Vec::new();
        // From north to south, so that crowns cover what is behind them.
        let mut objects: Vec<&Object> = map.objects.iter().collect();
        objects.sort_by_key(|o| (std::cmp::Reverse(o.z), o.id));
        for object in objects {
            let name = object.template.as_str();
            let place = canvas.place(object);
            let shade = |canvas: &mut Canvas, radius: f32| {
                canvas.spot((place.0 - SUN[0] * radius, place.1 + SUN[2] * radius), radius, [0.0; 3], 0.38)
            };
            let lively = 0.8 + 0.4 * chance(object.id as i32, 7);
            if let Some(actor) = name.strip_prefix("actor|") {
                if actor.starts_with("geology/") || actor.contains("rock") {
                    canvas.ball(place, size(1.3, 0.5), [0.3, 0.28, 0.25]);
                } else if actor.contains("bush") || actor.contains("flora/trees") {
                    canvas.ball(place, size(1.6, 0.6), scaled([0.13, 0.17, 0.06], lively));
                } else if actor.contains("flora/") {
                    canvas.spot(place, size(1.0, 0.4), scaled([0.2, 0.24, 0.09], lively), 0.5);
                }
            } else if name.contains("civil_centre") || name.contains("civic_centre") {
                centers.push((place, object.player));
            } else if name.contains("structures/") || name.contains("ruins/") {
                self.draw_building(object, canvas);
            } else if name.starts_with("gaia/tree/") || name.starts_with("gaia/fruit/") {
                let (colour, radius) = crown(name);
                let radius = size(radius, 0.9);
                shade(canvas, radius);
                canvas.ball(place, radius, scaled(colour, lively));
            } else if name.starts_with("gaia/ore/") || name.starts_with("gaia/rock/") {
                let radius = size(if name.contains("small") { 3.5 } else { 5.5 }, 1.3);
                shade(canvas, radius);
                canvas.ball(
                    place,
                    radius,
                    if name.contains("ore") {
                        [0.42, 0.24, 0.12]
                    } else {
                        [0.52, 0.5, 0.46]
                    },
                );
            } else if name.starts_with("gaia/treasure") {
                canvas.ball(place, size(2.0, 0.9), [0.75, 0.5, 0.1]);
            } else if name.starts_with("gaia/fish") {
                canvas.spot(place, size(2.5, 0.9), [0.6, 0.7, 0.72], 0.35);
            } else if name.starts_with("gaia/fauna") {
                canvas.ball(place, size(1.2, 0.6), [0.25, 0.17, 0.1]);
            } else if name.contains("units/") && object.player > 0 {
                canvas.ball(place, size(1.2, 0.6), self.colour_of(object.player));
            }
        }
        for (place, player) in centers {
            let radius = 6.5 * FINER as f32;
            canvas.spot((place.0 + 1.5, place.1 + 2.5), radius + 1.5, [0.0; 3], 0.45);
            canvas.spot(place, radius, [0.85, 0.82, 0.74], 1.0);
            canvas.ball(
                place,
                radius - 2.2 * FINER as f32 / 2.0,
                scaled(mix(self.colour_of(player), [1.0; 3], 0.06), 1.25),
            );
        }
    }

    fn colour_of(&self, player: u8) -> Colour {
        self.players.get(usize::from(player)).copied().unwrap_or([0.5; 3])
    }

    fn draw_building(&self, object: &Object, canvas: &mut Canvas) {
        let Ok(template) = self.templates.load(&object.template, &mut Vec::new()) else {
            return;
        };
        let number = |part: &str| {
            template
                .text_at(&format!("Obstruction/Static/@{part}"))
                .and_then(|t| t.trim().parse::<f32>().ok())
        };
        let (Some(width), Some(depth)) = (number("width"), number("depth")) else {
            return;
        };
        let extent = (width * canvas.scale, depth * canvas.scale);
        let (place, angle) = (canvas.place(object), object.angle as f32 / 65536.0);
        let fields = object.template.contains("field");
        let colour = if fields { [0.32, 0.25, 0.09] } else { [0.42, 0.27, 0.17] };
        let colour = if object.player > 0 {
            mix(colour, self.colour_of(object.player), 0.35)
        } else {
            colour
        };
        if !fields {
            let far = extent.0.min(extent.1) * 0.22;
            canvas.roof((place.0 - SUN[0] * far, place.1 + SUN[2] * far), extent, angle, [0.02; 3]);
        }
        canvas.roof(place, extent, angle, colour);
    }
}
