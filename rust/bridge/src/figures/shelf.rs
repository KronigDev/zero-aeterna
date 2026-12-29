//! All pieces, and how they are put together. Nothing here needs Godot, so that other threads can do it.
use flate2::read::ZlibDecoder;
use godot::builtin::{Vector2, Vector3, Vector4};
use serde_json::Value;
use std::collections::HashMap;
use std::fs::File;
use std::io::Read;
use std::path::Path;

const VERTEX: usize = 52;
pub const LEVELS: usize = 3;
const PICTURES: u8 = 255;
/// Corners with this number have their place on the sheet of the animals.
const SECOND_SHEET: u8 = 254;
/// Number of the surface with glowing coals, as in tools/world/surfaces.py.
const EMBERS: u8 = 56;
const SPOTS: usize = 10;

struct Strip {
    first: f32,
    height: f32,
    border: bool,
}

#[derive(Clone, Copy, Default)]
struct Level {
    vertices: usize,
    at: usize,
    indices: usize,
    index_at: usize,
    /// Lengths of what is in the file if it was squeezed, otherwise 0.
    squeezed: usize,
    index_squeezed: usize,
    /// Corners are counted with four bytes instead of two.
    wide: bool,
}

/// A piece as the table of its pack describes it.
#[derive(Clone, Copy, Default)]
struct Piece {
    pack: usize,
    levels: [Level; LEVELS],
    radius: f32,
    height: f32,
}

pub struct Skeleton {
    pub name: String,
    pub pack: usize,
    pub half: bool,
    pub bones: usize,
    pub rows: usize,
    pub at: usize,
    pub clips: Vec<Value>,
}

/// Colour of a slot: a fixed one, or that of the player made brighter or darker.
#[derive(Clone, Copy)]
struct Paint {
    colour: [f32; 3],
    player: f32,
}

#[derive(Default)]
struct Corners {
    points: Vec<Vector3>,
    normals: Vec<Vector3>,
    /// With the direction of the third axis.
    tangents: Vec<Vector4>,
    uvs: Vec<Vector2>,
    /// Bones, weights, tint and traits, four bytes each.
    values: Vec<[u8; 16]>,
    indices: Vec<u32>,
}

/// What Godot sends to the graphics card, in its small format.
pub struct Surface {
    pub material: String,
    pub vertices: Vec<u8>,
    pub attributes: Vec<u8>,
    pub indices: Vec<u8>,
    pub vertex_count: usize,
    pub index_count: usize,
    pub low: Vector3,
    pub size: Vector3,
    pub uv_scale: Vector2,
}

impl Surface {
    pub fn bytes(&self) -> usize {
        self.vertices.len() + self.attributes.len() + self.indices.len()
    }
}

struct Pack {
    file: File,
    /// Where the numbers begin.
    start: usize,
    /// What its pieces are painted with: `figure` for everything with bones, or the name of another material.
    material: String,
}

#[cfg(windows)]
fn read_at(file: &File, buffer: &mut [u8], at: u64) -> std::io::Result<usize> {
    std::os::windows::fs::FileExt::seek_read(file, buffer, at)
}

#[cfg(unix)]
fn read_at(file: &File, buffer: &mut [u8], at: u64) -> std::io::Result<usize> {
    std::os::unix::fs::FileExt::read_at(file, buffer, at)
}

impl Pack {
    /// What is in the file at this place; less if it ends too early.
    fn read(&self, at: usize, length: usize) -> Vec<u8> {
        let mut bytes = vec![0; length];
        let mut done = 0;
        while done < length {
            match read_at(&self.file, &mut bytes[done..], (self.start + at + done) as u64) {
                Ok(count) if count > 0 => done += count,
                _ => break,
            }
        }
        bytes.truncate(done);
        bytes
    }

    /// Numbers that were squeezed: first all first bytes of the entries, then all second ones and so on.
    fn unfold(&self, at: usize, squeezed: usize, count: usize, size: usize) -> Vec<u8> {
        if squeezed == 0 {
            return self.read(at, count * size);
        }
        let mut columns = Vec::with_capacity(count * size);
        if ZlibDecoder::new(self.read(at, squeezed).as_slice()).read_to_end(&mut columns).is_err() || columns.len() != count * size {
            return Vec::new();
        }
        let mut rows = vec![0u8; columns.len()];
        for (k, column) in columns.chunks_exact(count.max(1)).enumerate() {
            for (row, value) in rows.chunks_exact_mut(size).zip(column) {
                row[k] = *value;
            }
        }
        rows
    }
}

/// Places on a model where something burns or could burn.
#[derive(Clone, Default)]
pub struct Marks {
    /// Glowing coals: place and radius.
    pub fires: Vec<Vector4>,
    /// Where the smoke of each of them comes out.
    pub outlets: Vec<Vector3>,
    pub summit: Vector3,
    /// Spread over walls and roofs.
    pub spots: Vec<Vector3>,
}

impl Marks {
    fn find(corners: &Corners) -> Self {
        let mut marks = Self::default();
        let mut coals: Vec<(Vector3, f32)> = Vec::new();
        let embers: Vec<Vector3> = corners.points.iter().zip(&corners.values).filter(|(_, v)| v[15] == EMBERS).map(|(p, _)| *p).collect();
        marks.summit = corners.points.iter().copied().fold(Vector3::ZERO, |a, b| if b.y > a.y { b } else { a });
        for point in &embers {
            match coals.iter_mut().find(|c| (c.0 / c.1).distance_to(*point) < 1.3) {
                Some(heap) => *heap = (heap.0 + *point, heap.1 + 1.0),
                None => coals.push((*point, 1.0)),
            }
        }
        for (sum, count) in &coals {
            let middle = *sum / *count;
            let radius = embers.iter().filter(|p| p.distance_to(middle) < 2.6).map(|p| Vector2::new(p.x - middle.x, p.z - middle.z).length()).fold(0.1, f32::max);
            marks.fires.push(Vector4::new(middle.x, middle.y, middle.z, radius));
            // A chimney or a roof above it: there the smoke comes out.
            let above = corners.points.iter().filter(|p| Vector2::new(p.x - middle.x, p.z - middle.z).length() < 1.35 && p.y > middle.y + 0.9);
            let top = above.max_by(|a, b| a.y.total_cmp(&b.y));
            marks.outlets.push(top.map_or(middle, |t| {
                let rim: Vec<Vector3> = corners.points.iter().filter(|p| p.y > t.y - 0.15 && p.distance_to(*t) < 1.6).copied().collect();
                rim.iter().fold(Vector3::ZERO, |a, b| a + *b) / rim.len() as f32
            }));
        }
        // The larger a triangle the more likely it burns there; always the same ones for the same model.
        let low = marks.summit.y * 0.35;
        let areas: Vec<(f32, Vector3)> = corners.indices.as_chunks::<3>().0.iter().filter_map(|t| {
            let [a, b, c] = [0, 1, 2].map(|i| corners.points[t[i] as usize]);
            let (middle, normal) = ((a + b + c) / 3.0, corners.normals[t[0] as usize]);
            (middle.y > low && normal.y > -0.1).then(|| ((b - a).cross(c - a).length() / 2.0, middle))
        }).collect();
        let all: f32 = areas.iter().map(|a| a.0).sum();
        for i in 0..SPOTS {
            // Numbers that keep away from each other.
            let mut goal = (i as f32 * 0.618_034 + 0.31).fract() * all;
            if let Some((_, place)) = areas.iter().find(|(area, _)| { goal -= area; goal <= 0.0 }) {
                marks.spots.push(*place);
            }
        }
        marks
    }

    /// As a list of numbers, for the file with the marks of all models.
    pub fn to_numbers(&self) -> [Vec<f32>; 4] {
        let points = |list: &[Vector3]| list.iter().flat_map(|p| [p.x, p.y, p.z]).map(short).collect();
        [self.fires.iter().flat_map(|f| [f.x, f.y, f.z, f.w]).map(short).collect(), points(&self.outlets), points(&[self.summit]), points(&self.spots)]
    }

    pub fn from_numbers(numbers: &[Vec<f32>; 4]) -> Self {
        let points = |list: &[f32]| list.as_chunks::<3>().0.iter().map(|p| Vector3::new(p[0], p[1], p[2])).collect::<Vec<_>>();
        Self { fires: numbers[0].as_chunks::<4>().0.iter().map(|f| Vector4::new(f[0], f[1], f[2], f[3])).collect(), outlets: points(&numbers[1]), summit: points(&numbers[2]).first().copied().unwrap_or_default(), spots: points(&numbers[3]) }
    }
}

fn short(value: f32) -> f32 {
    (value * 1000.0).round() / 1000.0
}

fn at(value: &Value, key: &str) -> usize {
    value[key].as_u64().unwrap_or(0) as usize
}

fn hex(text: &str) -> Option<[f32; 3]> {
    let n = u32::from_str_radix(text.strip_prefix('#')?, 16).ok()?;
    Some([16, 8, 0].map(|s| ((n >> s) & 255) as f32 / 255.0))
}

/// `#rrggbb`, `player` or `player:0.7` for a darker one.
fn paint(value: &Value) -> Option<Paint> {
    let text = value.as_str()?;
    if let Some(rest) = text.strip_prefix("player") {
        let light = rest.strip_prefix(':').and_then(|t| t.parse().ok()).unwrap_or(1.0);
        return Some(Paint { colour: [light; 3], player: 1.0 });
    }
    hex(text).map(|colour| Paint { colour, player: 0.0 })
}

/// From the space of Blender (z up, front to -y) to that of Godot (y up, front to +z).
fn turned(v: [f32; 3]) -> [f32; 3] {
    [v[0], v[2], -v[1]]
}

fn f32_at(bytes: &[u8], at: usize) -> f32 {
    f32::from_le_bytes(bytes[at..at + 4].try_into().unwrap_or_default())
}

fn i16_at(bytes: &[u8], at: usize) -> f32 {
    f32::from(i16::from_le_bytes([bytes[at], bytes[at + 1]])) / 32767.0
}

/// A number from 0 to 1 in two bytes.
fn half(value: f32) -> [u8; 2] {
    ((value * 65535.0).clamp(0.0, 65535.0) as u16).to_le_bytes()
}

/// Direction of the surface and of its picture as one turn: its axis folded into two numbers, and its angle, which also says
/// where the third direction points. The shaders of Godot unfold it again.
fn turn_of(normal: Vector3, tangent: Vector4) -> ([f32; 2], f32) {
    let normal = normal.try_normalized().unwrap_or(Vector3::UP);
    let along = Vector3::new(tangent.x, tangent.y, tangent.z);
    let along = (along - normal * normal.dot(along)).try_normalized().unwrap_or_else(|| normal.cross(if normal.x.abs() < 0.9 { Vector3::RIGHT } else { Vector3::UP }).normalized());
    let across = normal.cross(along);
    // Rows of the turn; the largest part of its quaternion comes first, for the sake of precision.
    let m = [[along.x, across.x, normal.x], [along.y, across.y, normal.y], [along.z, across.z, normal.z]];
    let squares = [1.0 + m[0][0] + m[1][1] + m[2][2], 1.0 + m[0][0] - m[1][1] - m[2][2], 1.0 - m[0][0] + m[1][1] - m[2][2], 1.0 - m[0][0] - m[1][1] + m[2][2]];
    let most = (1..4).fold(0, |a, b| if squares[b] > squares[a] { b } else { a });
    let s = squares[most].max(0.0).sqrt() * 2.0;
    let (w, x, y, z) = match most {
        0 => (s / 4.0, (m[2][1] - m[1][2]) / s, (m[0][2] - m[2][0]) / s, (m[1][0] - m[0][1]) / s),
        1 => ((m[2][1] - m[1][2]) / s, s / 4.0, (m[0][1] + m[1][0]) / s, (m[0][2] + m[2][0]) / s),
        2 => ((m[0][2] - m[2][0]) / s, (m[0][1] + m[1][0]) / s, s / 4.0, (m[1][2] + m[2][1]) / s),
        _ => ((m[1][0] - m[0][1]) / s, (m[0][2] + m[2][0]) / s, (m[1][2] + m[2][1]) / s, s / 4.0),
    };
    let sign = if w < 0.0 { -1.0 } else { 1.0 };
    let angle = 2.0 * (w * sign).min(1.0).acos() / std::f32::consts::PI;
    // The shaders turn the other way round.
    let axis = (Vector3::new(x, y, z) * -sign).try_normalized().unwrap_or(Vector3::UP);
    let flat = axis / (axis.x.abs() + axis.y.abs() + axis.z.abs());
    let away = |v: f32| if v >= 0.0 { 1.0 } else { -1.0 };
    let folded = if flat.z >= 0.0 { [flat.x, flat.y] } else { [(1.0 - flat.y.abs()) * away(flat.x), (1.0 - flat.x.abs()) * away(flat.y)] };
    let angle = if tangent.w < 0.0 { ((1.0 - angle) * 0.5).clamp(0.0, 0.49999) } else { (angle * 0.5 + 0.5).clamp(0.500_008, 1.0) };
    (folded.map(|v| v * 0.5 + 0.5), angle)
}

impl Corners {
    fn to_surface(&self, material: String) -> Surface {
        let (low, high) = self.points.iter().fold((Vector3::splat(f32::INFINITY), Vector3::splat(f32::NEG_INFINITY)), |(a, b), p| (a.coord_min(*p), b.coord_max(*p)));
        let size = (high - low).coord_max(Vector3::splat(1e-5));
        let count = self.points.len();
        let (mut vertices, mut turns, mut attributes) = (Vec::with_capacity(count * 12), Vec::with_capacity(count * 4), Vec::with_capacity(count * 20));
        for ((point, normal), tangent) in self.points.iter().zip(&self.normals).zip(&self.tangents) {
            let (axis, angle) = turn_of(*normal, *tangent);
            let place = (*point - low) / size;
            for value in [place.x, place.y, place.z, angle] {
                vertices.extend(half(value));
            }
            turns.extend(axis.into_iter().flat_map(half));
        }
        vertices.extend(turns);
        let uv_scale = self.uvs.iter().fold(Vector2::splat(1e-4), |a, b| a.coord_max(b.abs())) * 2.0;
        for (uv, values) in self.uvs.iter().zip(&self.values) {
            attributes.extend(half(uv.x / uv_scale.x + 0.5));
            attributes.extend(half(uv.y / uv_scale.y + 0.5));
            attributes.extend(values);
        }
        let indices = if count <= 1 << 16 { self.indices.iter().flat_map(|i| (*i as u16).to_le_bytes()).collect() } else { self.indices.iter().flat_map(|i| i.to_le_bytes()).collect() };
        Surface { material, vertices, attributes, indices, vertex_count: count, index_count: self.indices.len(), low, size, uv_scale }
    }
}

#[derive(Default)]
pub struct Shelf {
    /// Every pack that is open. Its numbers are only read when a figure needs them.
    packs: Vec<Pack>,
    sheet: f32,
    cells_from: f32,
    cell: f32,
    slots: Vec<String>,
    strips: Vec<Strip>,
    strip_numbers: HashMap<String, u8>,
    pieces: HashMap<String, Piece>,
    pub skeletons: Vec<Skeleton>,
    pub recipes: HashMap<String, Value>,
    pub stances: HashMap<String, Value>,
}

/// A piece of a recipe with what is special about it there.
fn entry(value: &Value) -> (&str, &Value) {
    match value {
        Value::Array(pair) => (pair.first().and_then(Value::as_str).unwrap_or(""), pair.get(1).unwrap_or(&Value::Null)),
        other => (other.as_str().unwrap_or(""), &Value::Null),
    }
}

impl Shelf {
    /// Read the table of a pack made by `tools/figures`. Several packs may be read one after the other.
    pub fn open(&mut self, path: &Path) -> Result<(), String> {
        let bad = |e: std::io::Error| format!("{}: {e}", path.display());
        let mut file = File::open(path).map_err(bad)?;
        let mut start = [0; 16];
        file.read_exact(&mut start).map_err(bad)?;
        if &start[..8] != b"ZAFIGUR1" {
            return Err(format!("{} is no pack", path.display()));
        }
        let length = u64::from_le_bytes(start[8..].try_into().unwrap_or_default()) as usize;
        let mut table = vec![0; length];
        file.read_exact(&mut table).map_err(bad)?;
        let header: Value = serde_json::from_slice(&table).map_err(|e| format!("{}: {e}", path.display()))?;
        let list = |key: &str| header[key].as_array().into_iter().flatten();
        let material = header["material"].as_str().unwrap_or("figure").to_owned();
        if material == "figure" {
            self.sheet = at(&header, "sheet") as f32;
            self.cells_from = at(&header, "cells_from") as f32;
            self.cell = at(&header, "cell") as f32;
            self.slots = list("slots").filter_map(|s| s.as_str().map(str::to_owned)).collect();
            self.strips.clear();
            for (i, strip) in list("strips").enumerate() {
                let name = strip["name"].as_str().unwrap_or("").to_owned();
                self.strips.push(Strip { first: at(strip, "first") as f32, height: at(strip, "height") as f32, border: name.starts_with("border_") });
                self.strip_numbers.insert(name, i as u8);
            }
        }
        for piece in list("pieces") {
            let mut levels = [Level::default(); LEVELS];
            for (level, l) in levels.iter_mut().zip(piece["levels"].as_array().into_iter().flatten()) {
                *level = Level { vertices: at(l, "vertices"), at: at(l, "at"), indices: at(l, "indices"), index_at: at(l, "index_at"), squeezed: at(l, "squeezed"), index_squeezed: at(l, "index_squeezed"), wide: l["wide"].as_bool().unwrap_or(false) };
            }
            let size = |key: &str| piece[key].as_f64().unwrap_or(0.0) as f32;
            self.pieces.insert(piece["name"].as_str().unwrap_or("").to_owned(), Piece { pack: self.packs.len(), levels, radius: size("radius"), height: size("height") });
        }
        for s in list("skeletons") {
            self.skeletons.push(Skeleton { name: s["name"].as_str().unwrap_or("").to_owned(), pack: self.packs.len(), half: s["half"].as_bool().unwrap_or(false), bones: s["bones"].as_array().map_or(0, Vec::len), rows: at(s, "rows"), at: at(s, "at"), clips: s["clips"].as_array().cloned().unwrap_or_default() });
        }
        self.packs.push(Pack { file, start: 16 + length, material });
        Ok(())
    }

    pub fn read(&self, pack: usize, at: usize, length: usize) -> Vec<u8> {
        self.packs[pack].read(at, length)
    }

    fn look(&self, actor: &str, look: usize) -> Option<&Value> {
        self.recipes.get(actor)?["looks"].get(look)
    }

    /// The pieces of a look that are there at a level.
    fn entries(look: &Value, level: usize) -> impl Iterator<Item = (&str, &Value)> {
        look["pieces"].as_array().into_iter().flatten().map(entry).filter(move |(_, own)| level as u64 <= own["last"].as_u64().unwrap_or(9))
    }

    /// How many levels of detail a look has. Small things have nothing to show from far away.
    pub fn levels(&self, actor: &str, look: usize) -> usize {
        let Some(look) = self.look(actor, look) else { return 0 };
        (0..LEVELS).take_while(|level| Self::entries(look, *level).any(|(name, _)| self.pieces.get(name).is_some_and(|p| p.levels[*level].indices > 0))).count()
    }

    /// Pieces that a look names but nobody has made.
    pub fn unknown(&self, actor: &str, look: usize) -> Vec<String> {
        self.look(actor, look).into_iter().flat_map(|l| Self::entries(l, 0)).filter(|(name, _)| !self.pieces.contains_key(*name)).map(|(name, _)| name.to_owned()).collect()
    }

    /// How far one look reaches around its middle (x) and upwards (y).
    pub fn extent(&self, actor: &str, look: usize) -> Vector2 {
        let mut size = Vector2::ZERO;
        for (name, own) in self.look(actor, look).into_iter().flat_map(|l| Self::entries(l, 0)) {
            if let Some(piece) = self.pieces.get(name) {
                let scale = own["size"].as_f64().unwrap_or(1.0) as f32;
                let shift = [0, 1, 2].map(|i| own["at"].get(i).and_then(Value::as_f64).unwrap_or(0.0) as f32);
                size.x = size.x.max(piece.radius * scale + shift[0].hypot(shift[2]));
                size.y = size.y.max(piece.height * scale + shift[1]);
            }
        }
        size
    }

    fn corners(&self, actor: &str, look: usize, level: usize) -> Vec<(String, Corners)> {
        let mut groups = Vec::new();
        if let Some(look) = self.look(actor, look) {
            for (name, own) in Self::entries(look, level) {
                self.piece(look, name, own, level, &mut groups);
            }
        }
        groups
    }

    /// One level of a look, one surface for every kind of paint.
    pub fn bake(&self, actor: &str, look: usize, level: usize) -> Vec<Surface> {
        surfaces(self.corners(actor, look, level))
    }

    /// A single piece, for things that fly.
    pub fn bake_piece(&self, name: &str, level: usize) -> Vec<Surface> {
        let mut groups = Vec::new();
        self.piece(&Value::Null, name, &Value::Null, level, &mut groups);
        surfaces(groups)
    }

    /// Where a look burns and smokes. Only things made of stone and wood do.
    pub fn marks(&self, actor: &str, look: usize) -> Marks {
        self.corners(actor, look, 0).iter().find(|g| g.0 == "works").map(|(_, corners)| Marks::find(corners)).unwrap_or_default()
    }

    fn piece(&self, look: &Value, name: &str, own: &Value, level: usize, groups: &mut Vec<(String, Corners)>) {
        let Some(piece) = self.pieces.get(name) else { return };
        let part = piece.levels[level];
        if part.indices == 0 {
            return;
        }
        let pack = &self.packs[piece.pack];
        let figure = pack.material == "figure";
        let step = if part.wide { 4 } else { 2 };
        let bytes = pack.unfold(part.at, part.squeezed, part.vertices, VERTEX);
        let order = pack.unfold(part.index_at, part.index_squeezed, part.indices, step);
        if bytes.len() < part.vertices * VERTEX || order.len() < part.indices * step {
            return;
        }
        let group = groups.iter().position(|g| g.0 == pack.material).unwrap_or_else(|| {
            groups.push((pack.material.clone(), Corners::default()));
            groups.len() - 1
        });
        let out = &mut groups[group].1;
        let value = |key: &str| if own[key].is_null() { &look[key] } else { &own[key] };
        let paints: Vec<Paint> = self.slots.iter().map(|slot| paint(value(slot)).unwrap_or(Paint { colour: [1.0; 3], player: f32::from(u8::from(slot == "player")) })).collect();
        let strip = |key: &str| value(key).as_str().and_then(|n| self.strip_numbers.get(n)).copied();
        let (cloth, border) = (strip("cloth"), strip("border"));
        let cloths = ["linen", "wool"].map(|n| self.strip_numbers.get(n).copied().unwrap_or(254));
        let (face, emblem) = (value("face").as_u64().unwrap_or(0) as f32, value("emblem").as_u64().unwrap_or(0) as f32);
        let (bit, bone) = (own["part"].as_u64().unwrap_or(0) as u8, own["bone"].as_u64().unwrap_or(0) as u8);
        let size = own["size"].as_f64().unwrap_or(1.0) as f32;
        let shift = own["at"].as_array().map(|a| [0, 1, 2].map(|i| a.get(i).and_then(Value::as_f64).unwrap_or(0.0) as f32)).unwrap_or_default();
        let turn = (own["turn"].as_f64().unwrap_or(0.0) as f32).to_radians().sin_cos();
        let around = |v: [f32; 3]| [v[0] * turn.1 + v[2] * turn.0, v[1], v[2] * turn.1 - v[0] * turn.0];
        let first = out.points.len() as u32;
        out.points.reserve(part.vertices);
        for bytes in bytes.as_chunks::<VERTEX>().0 {
            let p = around(turned([0, 4, 8].map(|o| f32_at(bytes, o))));
            let n = around(turned([12, 14, 16].map(|o| i16_at(bytes, o))));
            let t = around(turned([18, 20, 22].map(|o| i16_at(bytes, o))));
            out.points.push(Vector3::new(p[0] * size + shift[0], p[1] * size + shift[1], p[2] * size + shift[2]));
            out.normals.push(Vector3::new(n[0], n[1], n[2]));
            // Pictures count downwards, so the second direction of the surface is the other way round.
            out.tangents.push(Vector4::new(t[0], t[1], t[2], -i16_at(bytes, 24)));
            let (mut x, mut y) = (f32_at(bytes, 28), f32_at(bytes, 32));
            let b = &bytes[36..];
            let (slot, cell, number) = (usize::from(b[12]), b[13], b[14]);
            let mut bit = bit;
            let mut picture = |k: f32| {
                x = ((k % 16.0) * self.cell + 2.0 + x * (self.cell - 4.0)) / self.sheet;
                y = (self.cells_from + (k / 16.0).floor() * self.cell + 2.0 + y * (self.cell - 4.0)) / self.sheet;
            };
            if !figure {
                // Here the cell says which part a corner belongs to, or which picture of the people it shows.
                if number == PICTURES {
                    picture(12.0 + f32::from(cell) - 128.0);
                } else {
                    bit += cell;
                }
            } else if number == PICTURES {
                picture(if cell == 2 { face } else { 12.0 + emblem });
            } else if number != SECOND_SHEET {
                let other = if self.strips[usize::from(number)].border { border } else if cloths.contains(&number) { cloth } else { None };
                if let Some(other) = other {
                    let (from, to) = (&self.strips[usize::from(number)], &self.strips[usize::from(other)]);
                    let across = (y * self.sheet - from.first - 3.0) / (from.height - 6.0);
                    y = (to.first + 3.0 + across * (to.height - 6.0)) / self.sheet;
                }
            }
            out.uvs.push(Vector2::new(x, y));
            let paint = paints[slot];
            let tint = |c: usize| (f32::from(b[8 + c]) * paint.colour[c]).round() as u8;
            out.values.push([b[0] + bone, b[1] + bone, b[2] + bone, b[3] + bone, b[4], b[5], b[6], b[7], tint(0), tint(1), tint(2), b[11], bit, (paint.player * 255.0) as u8, slot as u8, number]);
        }
        let index = |o: usize| first + if step == 4 { u32::from_le_bytes([order[o], order[o + 1], order[o + 2], order[o + 3]]) } else { u32::from(u16::from_le_bytes([order[o], order[o + 1]])) };
        for i in (0..part.indices * step).step_by(3 * step) {
            // Godot shows the side from which the corners run clockwise.
            out.indices.extend([index(i), index(i + 2 * step), index(i + step)]);
        }
    }
}

fn surfaces(groups: Vec<(String, Corners)>) -> Vec<Surface> {
    groups.into_iter().filter(|g| !g.1.indices.is_empty()).map(|(material, corners)| corners.to_surface(material)).collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn numbers(bytes: &[u8]) -> Vec<i32> {
        bytes.as_chunks::<2>().0.iter().map(|b| i32::from(u16::from_le_bytes([b[0], b[1]]))).collect()
    }

    /// The same corners as Godot 4.8 itself packs them.
    #[test]
    fn corners_are_packed_like_godot_does_it() {
        let corners = Corners {
            points: vec![Vector3::new(1.0, 2.0, 3.0), Vector3::new(-1.0, 0.0, 3.0), Vector3::new(4.0, 5.0, 3.0)],
            normals: vec![Vector3::new(0.0, 1.0, 0.0); 3],
            tangents: vec![Vector4::new(1.0, 0.0, 0.0, 1.0); 3],
            uvs: vec![Vector2::new(0.25, 0.5), Vector2::new(0.75, 0.125), Vector2::new(1.5, 0.3)],
            values: vec![[7; 16]; 3],
            indices: vec![0, 1, 2],
        };
        let surface = corners.to_surface(String::new());
        assert_eq!(numbers(&surface.vertices), [26214, 26214, 0, 49151, 0, 0, 0, 49151, 65535, 65535, 0, 49151, 65535, 32767, 65535, 32767, 65535, 32767]);
        let uvs: Vec<i32> = surface.attributes.as_chunks::<20>().0.iter().flat_map(|b| numbers(&b[..4])).collect();
        assert_eq!(uvs, [38228, 65535, 49151, 40959, 65535, 52428]);
        assert_eq!((surface.uv_scale.x, surface.uv_scale.y), (3.0, 1.0));
    }

    #[test]
    fn directions_are_turned_like_godot_does_it() {
        let normals = [[0.0, 1.0, 0.0], [0.36, 0.48, 0.8], [-0.48, 0.6, -0.64], [0.0, -0.6, 0.8]].map(Vector3::from_array);
        let tangents = [Vector4::new(1.0, 0.0, 0.0, 1.0), Vector4::new(0.8, -0.6, 0.0, -1.0), Vector4::new(0.8, 0.0, -0.6, 1.0), Vector4::new(0.0, 0.8, 0.6, -1.0)];
        let godot = [(49151, [65535, 32767]), (23358, [46810, 28086]), (59178, [63014, 22685]), (15338, [6553, 58981])];
        for ((normal, tangent), (angle, axis)) in normals.into_iter().zip(tangents).zip(godot) {
            let own = turn_of(normal, tangent);
            let near = |a: f32, b: i32| ((a * 65535.0) as i32 - b).abs() <= 3;
            assert!(near(own.1, angle) && near(own.0[0], axis[0]) && near(own.0[1], axis[1]), "{own:?} instead of {angle} {axis:?}");
        }
    }
}
