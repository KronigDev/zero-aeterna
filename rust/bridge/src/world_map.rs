//! Gives Godot the ground, objects and environment of a map.
//!
//! The game uses x to the east and z to the north, Godot has z to the south. All values handed over are Godot's.
use crate::game::Game;
use crate::workshop::Workshop;
use data::map::{Map, TILE};
use godot::classes::mesh::{ArrayType, PrimitiveType};
use godot::classes::{ArrayMesh, Image, image};
use godot::prelude::*;
use rayon::prelude::*;
use std::path::Path;
use std::sync::Arc;

/// Tiles per side of one piece of ground.
const CHUNK: usize = 32;

#[derive(GodotClass)]
#[class(init, base = RefCounted)]
struct WorldMap {
    map: Option<Arc<Map>>,
    base: Base<RefCounted>,
}

impl WorldMap {
    fn map(&self) -> &Map {
        self.map.as_ref().expect("load() has to succeed first")
    }

    fn normal(&self, x: usize, z: usize) -> Vector3 {
        let map = self.map();
        let (west, east) = (map.height(x.saturating_sub(1), z), map.height(x + 1, z));
        let (south, north) = (map.height(x, z.saturating_sub(1)), map.height(x, z + 1));
        Vector3::new(west - east, 2.0 * TILE as f32, north - south).normalized()
    }
}

#[godot_api]
impl WorldMap {
    /// Tiles per side of one piece of ground.
    #[constant]
    const PIECE: i64 = CHUNK as i64;

    /// Load a map by its path without extension. Returns what went wrong, or nothing.
    #[func]
    fn load(&mut self, path: GString) -> GString {
        match Map::load(Path::new(&path.to_string())) {
            Ok(map) => {
                self.map = Some(Arc::new(map));
                GString::new()
            }
            Err(e) => GString::from(&e.to_string()),
        }
    }

    /// Use the map of a match.
    #[func]
    fn share(&mut self, game: Gd<Game>) {
        self.map = game.bind().map();
    }

    /// Use the map that is being edited, as it is now.
    #[func]
    fn take(&mut self, workshop: Gd<Workshop>) {
        self.map = workshop.bind().shared();
    }

    /// Side length in game units.
    #[func]
    fn side(&self) -> f32 {
        (self.map().size * TILE as usize) as f32
    }

    /// Number of pieces of ground per side.
    #[func]
    fn chunks(&self) -> i64 {
        self.map().size.div_ceil(CHUNK) as i64
    }

    #[func]
    fn height_at(&self, x: f32, z: f32) -> f32 {
        self.map().height_at(x, -z)
    }

    #[func]
    fn chunk(&self, column: i64, row: i64) -> Gd<ArrayMesh> {
        let map = self.map();
        let (x0, z0) = (column as usize * CHUNK, row as usize * CHUNK);
        let (w, h) = (CHUNK.min(map.size - x0), CHUNK.min(map.size - z0));
        let (mut points, mut normals, mut indices) = (Vec::new(), Vec::new(), Vec::new());
        for z in z0..=z0 + h {
            for x in x0..=x0 + w {
                points.push(Vector3::new((x * TILE as usize) as f32, map.height(x, z), -((z * TILE as usize) as f32)));
                normals.push(self.normal(x, z));
            }
        }
        for z in 0..h {
            for x in 0..w {
                let a = (z * (w + 1) + x) as i32;
                let (b, c, d) = (a + 1, a + w as i32 + 1, a + w as i32 + 2);
                let y = |i: i32| points[i as usize].y;
                // Split each tile along its flatter diagonal to avoid jagged ridges.
                let corners = if (y(a) - y(d)).abs() < (y(b) - y(c)).abs() { [a, c, d, a, d, b] } else { [a, c, b, b, c, d] };
                indices.extend(corners);
            }
        }
        let mut arrays = VarArray::new();
        arrays.resize(ArrayType::MAX.ord() as usize, &Variant::nil());
        arrays.set(ArrayType::VERTEX.ord() as usize, &PackedVector3Array::from(points).to_variant());
        arrays.set(ArrayType::NORMAL.ord() as usize, &PackedVector3Array::from(normals).to_variant());
        arrays.set(ArrayType::INDEX.ord() as usize, &PackedInt32Array::from(indices).to_variant());
        let mut mesh = ArrayMesh::new_gd();
        mesh.add_surface_from_arrays(PrimitiveType::TRIANGLES, &arrays);
        mesh
    }

    /// Texture number per tile; the first row is the southern edge.
    #[func]
    fn tiles(&self) -> Option<Gd<Image>> {
        let map = self.map();
        let bytes: Vec<u8> = map.tiles.iter().map(|&t| t.min(255) as u8).collect();
        Image::create_from_data(map.size as i32, map.size as i32, false, image::Format::R8, &PackedByteArray::from(bytes))
    }

    /// Height in game units per grid point; the first row is the southern edge.
    #[func]
    fn heights(&self) -> Option<Gd<Image>> {
        let map = self.map();
        let side = map.size + 1;
        let bytes: Vec<u8> = (0..side * side).flat_map(|i| map.height(i % side, i / side).to_le_bytes()).collect();
        Image::create_from_data(side as i32, side as i32, false, image::Format::RF, &PackedByteArray::from(bytes))
    }

    /// The landscape from above for the minimap, with a colour for every texture; the first row is the southern edge.
    #[func]
    fn overview(&self, side: i64, colours: PackedColorArray, water_height: f32, shallow: Color, deep: Color) -> Option<Gd<Image>> {
        let map = self.map();
        let step = map.size as f32 / side as f32;
        let sun = Vector3::new(-0.55, 0.62, 0.56).normalized();
        let colours = colours.to_vec();
        let height = |x: f32, z: f32| map.height_at(x * TILE as f32, z * TILE as f32);
        let mut bytes = vec![0; (side * side * 3) as usize];
        bytes.par_chunks_mut(side as usize * 3).enumerate().for_each(|(row, line)| {
            for (column, texel) in line.chunks_mut(3).enumerate() {
                let (x, z) = ((column as f32 + 0.5) * step, (row as f32 + 0.5) * step);
                let mut colour = Vector3::ZERO;
                for (dx, dz) in [(-0.4, -0.4), (0.4, -0.4), (-0.4, 0.4), (0.4, 0.4)] {
                    let at = |v: f32, d: f32| ((v + d * step.max(1.0)).max(0.0) as usize).min(map.size - 1);
                    let c = colours.get(usize::from(map.tiles[at(z, dz) * map.size + at(x, dx)])).copied().unwrap_or(Color::GRAY);
                    colour += Vector3::new(c.r, c.g, c.b) * 0.25;
                }
                let slope = |dx: f32, dz: f32| (height(x - dx, z - dz) - height(x + dx, z + dz)) / (1.6 * TILE as f32);
                let light = 0.72 + 0.62 * Vector3::new(slope(0.8, 0.0), 1.0, slope(0.0, 0.8)).normalized().dot(sun).max(0.0);
                let depth = water_height - height(x, z);
                colour = if depth > 0.0 {
                    let t = (depth / 14.0).clamp(0.0, 1.0).sqrt();
                    let water = Vector3::new(shallow.r, shallow.g, shallow.b).lerp(Vector3::new(deep.r, deep.g, deep.b), t);
                    (colour * light).lerp(water, (0.45 + depth / 5.0).min(1.0))
                } else {
                    colour * light
                };
                texel.copy_from_slice(&[colour.x, colour.y, colour.z].map(|v| (v.clamp(0.0, 1.0) * 255.0) as u8));
            }
        });
        Image::create_from_data(side as i32, side as i32, false, image::Format::RGB8, &PackedByteArray::from(bytes))
    }

    /// Name of the ground at a place.
    #[func]
    fn ground_name(&self, x: f32, z: f32) -> GString {
        let map = self.map();
        let at = |v: f32| ((v / TILE as f32).max(0.0) as usize).min(map.size - 1);
        map.textures.get(usize::from(map.tiles[at(-z) * map.size + at(x)])).map_or_else(GString::new, GString::from)
    }

    #[func]
    fn textures(&self) -> PackedStringArray {
        self.map().textures.iter().map(GString::from).collect()
    }

    /// Everything that stands on the map: parallel lists of numbers, templates, positions, turns and players.
    #[func]
    fn objects(&self) -> VarDictionary {
        let map = self.map();
        let unit = |v: i32| v as f32 / 65536.0;
        let position = |o: &data::map::Object| Vector3::new(unit(o.x), map.height_at(unit(o.x), unit(o.z)), -unit(o.z));
        vdict! {
            "number" => &map.objects.iter().map(|o| o.id as i32).collect::<PackedInt32Array>(),
            "template" => &map.objects.iter().map(|o| GString::from(&o.template)).collect::<PackedStringArray>(),
            "position" => &map.objects.iter().map(position).collect::<PackedVector3Array>(),
            "turn" => &map.objects.iter().map(|o| -(unit(o.angle) + std::f32::consts::PI)).collect::<PackedFloat32Array>(),
            "player" => &map.objects.iter().map(|o| i32::from(o.player)).collect::<PackedInt32Array>(),
        }
    }

    /// Value of the environment such as `SunColor/@r`, or the given default.
    #[func]
    fn environment(&self, path: GString, default: f32) -> f32 {
        self.map().environment.get(&path.to_string()).map_or(default, |n| n.text.trim().parse().unwrap_or(default))
    }

    /// The same for names, such as that of the sky.
    #[func]
    fn environment_text(&self, path: GString, default: GString) -> GString {
        self.map().environment.get(&path.to_string()).map(|n| n.text.trim()).filter(|t| !t.is_empty()).map_or(default, GString::from)
    }

    #[func]
    fn camera(&self, path: GString, default: f32) -> f32 {
        self.map().camera.get(&path.to_string()).map_or(default, |n| n.text.trim().parse().unwrap_or(default))
    }

    /// All ways for the camera as JSON text.
    #[func]
    fn flights(&self) -> GString {
        GString::from(&serde_json::to_string(&self.map().flights).unwrap_or_default())
    }

    /// Match settings as JSON text.
    #[func]
    fn settings(&self) -> GString {
        GString::from(&self.map().settings)
    }
}
