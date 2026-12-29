//! Small pictures of the whole map for the interface.
use crate::painter::flags;
use crate::stage::Stage;
use data::map::TILE;
use godot::classes::{Image, MultiMesh, image};
use godot::prelude::*;
use sim::kind::Shape;
use std::collections::{BTreeMap, HashMap};
use std::time::{SystemTime, UNIX_EPOCH};

/// What `dots` shows, one bit each.
const UNITS: i64 = 1;
const BUILDINGS: i64 = 2;
const RESOURCES: i64 = 4;

/// Signs on the map, in the order of the picture that has them.
const SIGNS: [&str; 5] = ["civil_centre", "wonder", "relic", "stone", "metal"];
/// Shapes that the shader of the map knows; signs come after them.
const ROUND: f32 = 0.0;
const SQUARE: f32 = 1.0;
const TREE: f32 = 2.0;
const PERSON: f32 = 3.0;
const HERO: f32 = 4.0;
const SIGN: f32 = 5.0;
/// Whoever has been hit blinks for so many seconds, in this rhythm.
const BLINKS: f64 = 12.0;
const BLINK: f64 = 0.85;
/// Signs of the same kind that are closer than this share of the map become one.
const CROWD: f32 = 10.0;

const INK: Color = Color::from_rgb(0.05, 0.035, 0.02);

/// A thing on the map: where its middle is and how large half of it is, both in maps.
struct Mark {
    layer: u8,
    shape: f32,
    at: Vector2,
    turn: f32,
    half: Vector2,
    colour: Color,
}

impl Mark {
    /// As the multimesh wants it. `grow` makes it larger all around, for the dark edge.
    fn put(&self, buffer: &mut Vec<f32>, colour: Color, grow: f32) {
        let (sin, cos) = self.turn.sin_cos();
        buffer.extend_from_slice(&[
            cos, sin, 0.0, self.at.x, //
            -sin, cos, 0.0, self.at.y, //
            colour.r, colour.g, colour.b, colour.a, //
            self.half.x, self.half.y, self.shape, grow,
        ]);
    }
}

struct Dot {
    layer: u8,
    x: f32,
    z: f32,
    half: [f32; 2],
    colour: [u8; 3],
    /// Dark edge, so that it stands out from the ground.
    edge: bool,
}

fn paint(pixels: &mut [u8], side: i32, x: f32, z: f32, half: [f32; 2], colour: [u8; 3], strength: u8) {
    let range = |middle: f32, half: f32| ((middle - half).round().max(0.0) as i32, ((middle + half).round() as i32).min(side));
    let ((left, right), (low, high)) = (range(x, half[0]), range(z, half[1]));
    for row in low..high.max(low + 1).min(side) {
        for column in left..right.max(left + 1).min(side) {
            let at = ((row * side + column) * 4) as usize;
            pixels[at..at + 3].copy_from_slice(&colour);
            pixels[at + 3] = pixels[at + 3].max(strength);
        }
    }
}

fn colour_of(kind: &str) -> Option<(u8, i64, Color)> {
    Some(match kind {
        "wood" => (0, RESOURCES, Color::from_rgba(0.13, 0.27, 0.11, 0.8)),
        "food" => (1, RESOURCES, Color::from_rgb(0.93, 0.48, 0.35)),
        "stone" => (1, RESOURCES, Color::from_rgb(0.84, 0.84, 0.81)),
        "metal" => (1, RESOURCES, Color::from_rgb(0.98, 0.78, 0.26)),
        "structure" => (2, BUILDINGS, Color::WHITE),
        "support" | "unit" => (3, UNITS, Color::WHITE),
        "hero" => (4, UNITS, Color::WHITE),
        _ => return None,
    })
}

#[godot_api(secondary)]
impl Stage {
    /// Everything the player knows of, as shapes for the shader of the minimap. Places are shares of the map, to the east and to the north.
    #[func]
    fn draw_map(&mut self, mut multimesh: Gd<MultiMesh>, shown: i64, signs: bool) {
        let Some(map) = self.map.as_ref() else { return };
        let share = 1.0 / (map.size * TILE as usize) as f32;
        let now = SystemTime::now().duration_since(UNIX_EPOCH).map_or(0.0, |t| t.as_secs_f64());
        let (before, mut hit) = (std::mem::take(&mut self.hit), HashMap::new());
        let mut marks = Vec::with_capacity(self.frame().shown.len());
        // Sign, owner and part of the map: how many there are, and the sum of their places.
        let mut crowds: BTreeMap<(usize, u8, i32, i32), (f32, Vector2, Color)> = BTreeMap::new();
        for object in &self.frame().shown {
            let sort = &self.frame().sorts[usize::from(object.sort)];
            let sign = SIGNS.iter().position(|s| *s == sort.minimap_sign);
            if object.flags & (flags::ON_TURRET | flags::CARCASS) != 0 {
                continue;
            }
            let Some((layer, wanted, mut colour)) = colour_of(&sort.minimap).or_else(|| sign.map(|_| (3, UNITS, Color::WHITE))) else { continue };
            if shown & wanted == 0 {
                continue;
            }
            if layer >= 2 {
                colour = self.colours.get(usize::from(object.owner)).map_or(Color::WHITE, |c| c.linear_to_srgb());
                if object.health < 0.999 {
                    let (health, since) = before.get(&object.id).copied().unwrap_or((1.0, f64::MIN));
                    let since = if object.health < health - 1e-4 { now } else { since };
                    hit.insert(object.id, (object.health, since));
                    if now - since < BLINKS && (now / BLINK).fract() < 0.5 {
                        colour = Color::WHITE;
                    }
                }
            }
            let at = Vector2::new(object.to[0], object.to[2]) * share;
            if signs && let Some(sign) = sign {
                let crowd = crowds.entry((sign, object.owner, (at.x * CROWD) as i32, (at.y * CROWD) as i32)).or_insert((0.0, Vector2::ZERO, colour));
                crowd.0 += 1.0;
                crowd.1 += at;
            }
            let (shape, half) = match sort.footprint {
                _ if layer == 0 => (TREE, Vector2::splat(2.6)),
                _ if layer == 4 => (HERO, Vector2::splat(4.0)),
                _ if layer == 3 => (PERSON, Vector2::splat(2.0)),
                Shape::Circle(radius) => (ROUND, Vector2::splat(radius.to_f32())),
                Shape::Square(width, depth) if layer == 2 => (SQUARE, Vector2::new(width.to_f32(), depth.to_f32()) * 0.5),
                Shape::Square(width, depth) => (ROUND, Vector2::splat(width.to_f32().min(depth.to_f32()) * 0.5)),
            };
            marks.push(Mark { layer, shape, at, turn: object.turn_to, half: half * share, colour });
        }
        marks.sort_by_key(|m| m.layer);
        marks.extend(crowds.into_iter().map(|((sign, ..), (count, sum, colour))| Mark { layer: 5, shape: SIGN + sign as f32, at: sum / count, turn: 0.0, half: Vector2::ZERO, colour }));
        let mut buffer = Vec::with_capacity(marks.len() * 32);
        for layer in marks.chunk_by(|a, b| a.layer == b.layer) {
            // All edges first: things that touch grow together instead of drawing lines across each other.
            if layer[0].layer > 0 {
                layer.iter().for_each(|m| m.put(&mut buffer, Color { a: 0.85, ..INK }, 1.0));
            }
            layer.iter().for_each(|m| m.put(&mut buffer, m.colour, 0.0));
        }
        self.hit = hit;
        let count = (buffer.len() / 16) as i32;
        if multimesh.get_instance_count() < count {
            multimesh.set_instance_count(count + count / 4 + 64);
        }
        buffer.resize(multimesh.get_instance_count() as usize * 16, 0.0);
        if !buffer.is_empty() {
            multimesh.set_buffer(&PackedFloat32Array::from(buffer));
        }
        multimesh.set_visible_instance_count(count);
    }

    /// Everything the player knows of as dots, seen from above; the first row is the southern edge.
    #[func]
    fn dots(&self, side: i64, shown: i64) -> Option<Gd<Image>> {
        let map = self.map.as_ref()?;
        let scale = side as f32 / (map.size * TILE as usize) as f32;
        let mut dots = Vec::new();
        for object in &self.frame().shown {
            let sort = &self.frame().sorts[usize::from(object.sort)];
            let own = self.colours.get(usize::from(object.owner)).map_or([255; 3], |c| {
                let c = c.linear_to_srgb();
                [c.r8(), c.g8(), c.b8()]
            });
            let (layer, wanted, colour) = match sort.minimap.as_str() {
                "wood" => (0, RESOURCES, [40, 78, 34]),
                "food" => (1, RESOURCES, [226, 116, 84]),
                "stone" => (1, RESOURCES, [205, 205, 198]),
                "metal" => (1, RESOURCES, [238, 188, 72]),
                "structure" => (2, BUILDINGS, own),
                "support" | "unit" => (3, UNITS, own),
                "hero" => (4, UNITS, own),
                _ => continue,
            };
            if shown & wanted == 0 || object.flags & (flags::ON_TURRET | flags::CARCASS) != 0 {
                continue;
            }
            let half = match sort.footprint {
                _ if layer == 0 => [0.5, 0.5],
                _ if layer >= 3 => [if layer == 4 { 2.6 } else { 1.6 }; 2],
                Shape::Circle(radius) => [(radius.to_f32() * scale).max(1.5); 2],
                Shape::Square(width, depth) => {
                    let (sin, cos) = (object.turn_to.sin().abs(), object.turn_to.cos().abs());
                    let (w, d) = (width.to_f32() * scale / 2.0, depth.to_f32() * scale / 2.0);
                    [(w * cos + d * sin).max(1.5), (w * sin + d * cos).max(1.5)]
                }
            };
            dots.push(Dot { layer, x: object.to[0] * scale, z: object.to[2] * scale, half, colour, edge: layer > 0 });
        }
        dots.sort_by_key(|d| d.layer);
        let mut pixels = vec![0u8; (side * side * 4) as usize];
        for dot in &dots {
            if dot.edge {
                paint(&mut pixels, side as i32, dot.x, dot.z, dot.half.map(|h| h + 1.0), [12, 9, 6], 150);
            }
            paint(&mut pixels, side as i32, dot.x, dot.z, dot.half, dot.colour, if dot.layer == 0 { 170 } else { 255 });
        }
        Image::create_from_data(side as i32, side as i32, false, image::Format::RGBA8, &PackedByteArray::from(pixels))
    }
}
