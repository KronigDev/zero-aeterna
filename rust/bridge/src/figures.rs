//! Puts people, animals and machines together from the pieces that were made in Blender.
//!
//! A recipe names the pieces of a unit and their colours. All of them end up in one mesh, so that a whole unit is drawn at
//! once; numbers in the corners say which part they belong to, so that the display can hide tools and loads.
//! The work is done by other threads, so that no picture has to wait for it.
use godot::classes::image::Format;
use godot::classes::{ArrayMesh, FileAccess, Image, ImageTexture, Material, Mesh, Os, ProjectSettings};
use godot::prelude::*;
use rayon::prelude::*;
use rayon::{ThreadPool, ThreadPoolBuilder};
use serde_json::Value;
use shelf::{LEVELS, Marks, Shelf, Surface};
use std::collections::HashMap;
use std::path::PathBuf;
use std::sync::Arc;
use std::sync::mpsc::{Receiver, Sender, channel};

mod shelf;

/// Corners with position, direction, picture and four free values in the small format of Godot 4.
const FORMAT: i64 = 34_896_614_359;
const TRIANGLES: i64 = 3;

/// What has to be known about actors apart from their looks.
#[derive(Default, serde::Deserialize)]
struct Names {
    /// Actors that look like another one.
    same: HashMap<String, String>,
    /// Decorations that float instead of lying on the ground below the water.
    floats: std::collections::HashSet<String>,
}

fn names() -> &'static Names {
    static NAMES: std::sync::OnceLock<Names> = std::sync::OnceLock::new();
    NAMES.get_or_init(|| serde_json::from_str(&FileAccess::get_file_as_string("res://art/aliases.json").to_string()).unwrap_or_default())
}

pub fn floats(actor: &str) -> bool {
    names().floats.contains(actor)
}

/// A file of the game on the disk: beside the project, or beside the program once it is installed.
fn on_disk(path: &GString) -> PathBuf {
    let own = PathBuf::from(ProjectSettings::singleton().globalize_path(path).to_string());
    if own.is_file() {
        return own;
    }
    let mut beside = PathBuf::from(Os::singleton().get_executable_path().to_string());
    beside.pop();
    beside.join(path.to_string().trim_start_matches("res://"))
}

/// One level of a model that another thread has put together.
struct Done {
    model: String,
    level: usize,
    growing: bool,
    surfaces: Vec<Surface>,
}

struct Workshop {
    pool: ThreadPool,
    done: Receiver<Done>,
    sender: Sender<Done>,
    /// Orders that have not been picked up yet.
    open: usize,
}

impl Default for Workshop {
    fn default() -> Self {
        let threads = std::thread::available_parallelism().map_or(2, |n| n.get().saturating_sub(1)).clamp(1, 6);
        let pool = ThreadPoolBuilder::new().num_threads(threads).thread_name(|i| format!("models {i}")).start_handler(|_| crate::runner::step_back()).build().expect("the system has to allow more threads");
        let (sender, done) = channel();
        Self { pool, done, sender, open: 0 }
    }
}

/// The marks of all models as `tools/world` leaves them, and the sizes of the files that they belong to.
#[derive(Default, serde::Deserialize, serde::Serialize)]
struct MarkFile {
    stamp: Vec<u64>,
    marks: HashMap<String, [Vec<f32>; 4]>,
}

#[derive(GodotClass)]
#[class(init, base = RefCounted)]
pub struct Figures {
    shelf: Arc<Shelf>,
    /// Paint of everything that has no bones, by the name that its pack gives, and the same for what is still being built.
    materials: HashMap<String, Gd<Material>>,
    growing: HashMap<String, Gd<Material>>,
    marks: HashMap<String, Marks>,
    workshop: Workshop,
    /// What went wrong while reading or composing.
    #[var]
    problems: PackedStringArray,
}

fn to_variant(value: &Value) -> Variant {
    match value {
        Value::Null => Variant::nil(),
        Value::Bool(b) => b.to_variant(),
        Value::Number(n) => n.as_i64().map_or_else(|| n.as_f64().unwrap_or(0.0).to_variant(), |i| i.to_variant()),
        Value::String(s) => GString::from(s).to_variant(),
        Value::Array(list) => list.iter().map(to_variant).collect::<VarArray>().to_variant(),
        Value::Object(map) => {
            let mut out = VarDictionary::new();
            for (k, v) in map {
                out.set(&GString::from(k), &to_variant(v));
            }
            out.to_variant()
        }
    }
}

impl Figures {
    fn shelf(&mut self) -> &mut Shelf {
        Arc::get_mut(&mut self.shelf).expect("everything is read before the first model is ordered")
    }

    fn complain(&mut self, problem: &str) {
        let problem = GString::from(&format!("figures: {problem}"));
        if !self.problems.contains(&problem) {
            self.problems.push(&problem);
        }
    }

    /// One surface for every kind of paint.
    fn to_mesh(&self, surfaces: &[Surface], growing: bool) -> Option<Gd<Mesh>> {
        if surfaces.is_empty() {
            return None;
        }
        let list: VarArray = surfaces.iter().map(|s| {
            let mut entry = vdict! {
                "format" => FORMAT,
                "primitive" => TRIANGLES,
                "vertex_data" => &PackedByteArray::from(s.vertices.as_slice()),
                "vertex_count" => s.vertex_count as i64,
                "attribute_data" => &PackedByteArray::from(s.attributes.as_slice()),
                "index_data" => &PackedByteArray::from(s.indices.as_slice()),
                "index_count" => s.index_count as i64,
                "aabb" => Aabb::new(s.low, s.size),
                "uv_scale" => Vector4::new(s.uv_scale.x, s.uv_scale.y, 0.0, 0.0),
            };
            let own = if growing { self.growing.get(&s.material) } else { None };
            if let Some(material) = own.or_else(|| self.materials.get(&s.material)) {
                entry.set("material", material);
            }
            entry.to_variant()
        }).collect();
        let mut mesh = ArrayMesh::new_gd();
        mesh.set("_surfaces", &list.to_variant());
        Some(mesh.upcast())
    }

    fn stamp() -> Vec<u64> {
        ["art/world/works.pack", "art/world/recipes_works.json"].map(|name| std::fs::metadata(on_disk(&GString::from(&format!("res://{name}")))).map_or(0, |m| m.len())).to_vec()
    }
}

#[godot_api]
impl Figures {
    /// Read a pack made by `tools/figures`. Several packs may be read one after the other.
    #[func]
    fn open(&mut self, path: GString) -> bool {
        let result = self.shelf().open(&on_disk(&path));
        result.map_err(|problem| self.complain(&problem)).is_ok()
    }

    /// Read which pieces every unit has: `units` by actor and `stances` with movements.
    #[func]
    fn open_recipes(&mut self, path: GString) -> bool {
        let text = FileAccess::get_file_as_string(&path).to_string();
        match serde_json::from_str::<Value>(&text) {
            Ok(mut all) => {
                let shelf = self.shelf();
                for (key, into) in [("units", &mut shelf.recipes), ("stances", &mut shelf.stances)] {
                    if let Some(map) = all[key].as_object_mut() {
                        into.extend(std::mem::take(map));
                    }
                }
                true
            }
            Err(error) => {
                self.complain(&format!("{path}: {error}"));
                false
            }
        }
    }

    /// Actors that look like another one, once all recipes are read.
    #[func]
    fn add_aliases(&mut self) {
        for (name, other) in &names().same {
            if let Some(recipe) = self.shelf.recipes.get(other).cloned() {
                self.shelf().recipes.entry(name.clone()).or_insert(recipe);
            } else {
                self.complain(&format!("nothing looks like {other}"));
            }
        }
    }

    /// Read where all models burn and smoke. Without that file it is found out when it is needed, which takes longer.
    #[func]
    fn open_marks(&mut self, path: GString) -> bool {
        let file: MarkFile = std::fs::read(on_disk(&path)).ok().and_then(|bytes| serde_json::from_slice(&bytes).ok()).unwrap_or_default();
        let fits = file.stamp == Self::stamp();
        if fits {
            self.marks = file.marks.iter().map(|(name, numbers)| (name.clone(), Marks::from_numbers(numbers))).collect();
        }
        fits
    }

    /// Find out where all models burn and smoke and write it down.
    #[func]
    fn write_marks(&self, path: GString) -> i64 {
        let all: Vec<(&String, usize)> = self.shelf.recipes.iter().filter(|(_, r)| r["skeleton"].as_str().is_none_or(str::is_empty)).flat_map(|(actor, r)| (0..r["looks"].as_array().map_or(0, Vec::len)).map(move |i| (actor, i))).collect();
        let shelf = &self.shelf;
        let marks: HashMap<String, [Vec<f32>; 4]> = all.par_iter().map(|(actor, look)| (format!("{actor}#{look}"), shelf.marks(actor, *look).to_numbers())).collect();
        let count = marks.len() as i64;
        let file = MarkFile { stamp: Self::stamp(), marks };
        let text = serde_json::to_vec(&file).unwrap_or_default();
        if std::fs::write(PathBuf::from(ProjectSettings::singleton().globalize_path(&path).to_string()), text).is_ok() { count } else { 0 }
    }

    #[func]
    fn knows(&self, actor: GString) -> bool {
        self.shelf.recipes.contains_key(&actor.to_string())
    }

    #[func]
    fn actors(&self) -> PackedStringArray {
        let mut names: Vec<&String> = self.shelf.recipes.keys().collect();
        names.sort();
        names.into_iter().map(GString::from).collect()
    }

    /// Everything a recipe says apart from its pieces, with `count` of its looks.
    #[func]
    fn recipe(&self, actor: GString) -> VarDictionary {
        let Some(recipe) = self.shelf.recipes.get(&actor.to_string()) else { return VarDictionary::new() };
        let mut out = VarDictionary::new();
        for (key, value) in recipe.as_object().into_iter().flatten().filter(|(k, _)| *k != "looks") {
            out.set(&GString::from(key), &to_variant(value));
        }
        out.set("count", recipe["looks"].as_array().map_or(0, Vec::len) as i64);
        out
    }

    #[func]
    fn stance(&self, name: GString) -> VarDictionary {
        self.shelf.stances.get(&name.to_string()).and_then(|s| to_variant(s).try_to().ok()).unwrap_or_default()
    }

    /// How many levels of detail a look has.
    #[func]
    fn levels(&mut self, actor: GString, look: i64) -> i64 {
        let actor = actor.to_string();
        for name in self.shelf.unknown(&actor, look as usize) {
            self.complain(&format!("no piece {name}"));
        }
        self.shelf.levels(&actor, look as usize) as i64
    }

    /// Have one level of a look put together by another thread; `model` says what it is for.
    #[func]
    fn order(&mut self, model: GString, actor: GString, look: i64, level: i64, growing: bool) {
        let (shelf, sender) = (self.shelf.clone(), self.workshop.sender.clone());
        let (model, actor) = (model.to_string(), actor.to_string());
        self.workshop.open += 1;
        self.workshop.pool.spawn_fifo(move || {
            let surfaces = shelf.bake(&actor, look as usize, level as usize);
            let _ = sender.send(Done { model, level: level as usize, growing, surfaces });
        });
    }

    /// How many orders have not been picked up yet.
    #[func]
    fn open_orders(&self) -> i64 {
        self.workshop.open as i64
    }

    /// The next finished order: `model`, `level`, `mesh` and `bytes`. Empty if none is ready.
    #[func]
    fn take_ready(&mut self) -> VarDictionary {
        let Ok(done) = self.workshop.done.try_recv() else { return VarDictionary::new() };
        self.workshop.open -= 1;
        let mut out = vdict! { "model" => &GString::from(&done.model), "level" => done.level as i64, "bytes" => done.surfaces.iter().map(Surface::bytes).sum::<usize>() as i64 };
        if let Some(mesh) = self.to_mesh(&done.surfaces, done.growing) {
            out.set("mesh", &mesh);
        }
        out
    }

    /// The meshes of one look, from the finest to the coarsest, at once.
    #[func]
    fn compose(&mut self, actor: GString, look: i64) -> Array<Gd<Mesh>> {
        let count = self.levels(actor.clone(), look).min(LEVELS as i64) as usize;
        let (shelf, actor) = (self.shelf.clone(), actor.to_string());
        let levels: Vec<Vec<Surface>> = self.workshop.pool.install(|| (0..count).into_par_iter().map(|level| shelf.bake(&actor, look as usize, level)).collect());
        levels.iter().filter_map(|surfaces| self.to_mesh(surfaces, false)).collect()
    }

    /// Where a look burns: `fires` with their radius, `outlets` of their smoke, `summit` and `spots` on the walls.
    #[func]
    fn marks(&mut self, actor: GString, look: i64) -> VarDictionary {
        let actor = actor.to_string();
        let marks = self.marks.entry(format!("{actor}#{look}")).or_insert_with(|| self.shelf.marks(&actor, look as usize));
        vdict! {
            "fires" => &PackedVector4Array::from(marks.fires.as_slice()),
            "outlets" => &PackedVector3Array::from(marks.outlets.as_slice()),
            "summit" => marks.summit,
            "spots" => &PackedVector3Array::from(marks.spots.as_slice()),
        }
    }

    /// A single piece, for things that fly.
    #[func]
    fn single(&mut self, name: GString, level: i64) -> Option<Gd<Mesh>> {
        self.to_mesh(&self.shelf.bake_piece(&name.to_string(), level.clamp(0, 2) as usize), false)
    }

    /// Paint for everything whose pack names this material.
    #[func]
    fn set_material(&mut self, name: GString, material: Gd<Material>) {
        self.materials.insert(name.to_string(), material);
    }

    /// The same for models that are ordered as growing.
    #[func]
    fn set_growing_material(&mut self, name: GString, material: Gd<Material>) {
        self.growing.insert(name.to_string(), material);
    }

    #[func]
    fn get_material(&self, name: GString) -> Option<Gd<Material>> {
        self.materials.get(&name.to_string()).cloned()
    }

    /// How far one look reaches around its middle (x) and upwards (y).
    #[func]
    fn extent(&self, actor: GString, look: i64) -> Vector2 {
        self.shelf.extent(&actor.to_string(), look as usize)
    }

    #[func]
    fn skeletons(&self) -> PackedStringArray {
        self.shelf.skeletons.iter().map(|s| GString::from(&s.name)).collect()
    }

    /// Movements of a skeleton: name, row, frames, fps, loops, hit and stride.
    #[func]
    fn clips(&self, skeleton: GString) -> VarArray {
        let name = skeleton.to_string();
        self.shelf.skeletons.iter().filter(|s| s.name == name).flat_map(|s| &s.clips).map(to_variant).collect()
    }

    /// Texture with all poses: three points per bone across, one row per pose.
    #[func]
    fn bones(&self, skeleton: GString) -> Option<Gd<ImageTexture>> {
        let name = skeleton.to_string();
        let s = self.shelf.skeletons.iter().find(|s| s.name == name)?;
        let size = if s.half { 24 } else { 48 };
        let bytes = self.shelf.read(s.pack, s.at, s.rows * s.bones * size);
        if bytes.len() < s.rows * s.bones * size {
            return None;
        }
        if s.half {
            // Rows and columns change their places and signs with the axes; the sign is the uppermost bit.
            let mut data = Vec::with_capacity(s.rows * s.bones * 24);
            for i in 0..s.rows * s.bones {
                let from = i * 24;
                let m: Vec<u16> = (0..12).map(|k| u16::from_le_bytes([bytes[from + k * 2], bytes[from + k * 2 + 1]])).collect();
                let row = |r: usize, sign: u16| [m[r * 4] ^ sign, m[r * 4 + 2] ^ sign, m[r * 4 + 1] ^ sign ^ 0x8000, m[r * 4 + 3] ^ sign];
                for value in [row(0, 0), row(2, 0), row(1, 0x8000)].into_iter().flatten() {
                    data.extend(value.to_le_bytes());
                }
            }
            let image = Image::create_from_data(s.bones as i32 * 3, s.rows as i32, false, Format::RGBAH, &PackedByteArray::from(data.as_slice()))?;
            return ImageTexture::create_from_image(&image);
        }
        let mut data = Vec::with_capacity(s.rows * s.bones * 48);
        for i in 0..s.rows * s.bones {
            let from = i * 48;
            let m: Vec<f32> = (0..12).map(|k| f32::from_le_bytes(bytes[from + k * 4..from + k * 4 + 4].try_into().unwrap_or_default())).collect();
            // Rows and columns change their places and signs with the axes.
            let row = |r: usize, sign: f32| [m[r * 4] * sign, m[r * 4 + 2] * sign, -m[r * 4 + 1] * sign, m[r * 4 + 3] * sign];
            for value in [row(0, 1.0), row(2, 1.0), row(1, -1.0)].into_iter().flatten() {
                data.extend(value.to_le_bytes());
            }
        }
        let image = Image::create_from_data(s.bones as i32 * 3, s.rows as i32, false, Format::RGBAF, &PackedByteArray::from(data.as_slice()))?;
        ImageTexture::create_from_image(&image)
    }
}
