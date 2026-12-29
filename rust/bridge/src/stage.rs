//! Draws everything that stands, walks or flies in a match.
//!
//! All objects of a model are drawn with a single call, so thousands of them cost little. The poses of living beings come
//! from a texture with the bones of every frame of every movement; each of them only needs two rows of it and a mixture.
use crate::cover::Wear;
use crate::painter::{ACTS, Act, Extra, Flight, Frame, LOADS, Ruin, Shown, Sort, TURN_SECONDS, flags};
use data::map::Map;
use godot::classes::geometry_instance_3d::ShadowCastingSetting;
use godot::classes::multi_mesh::TransformFormat;
use godot::classes::{Camera3D, Image, Material, Mesh, MultiMesh, MultiMeshInstance3D, Node3D};
use godot::prelude::*;
use sim::kind::{Lean, Shape};
use sim::obstacles::Id;
use std::collections::{BTreeMap, HashMap, HashSet};
use std::f32::consts::{PI, TAU};
use std::sync::Arc;

mod effects;
mod wakes;
mod felled;
mod hidden;
mod sites;

/// Transform, colour and four free values per instance.
const STRIDE: usize = 20;
/// Objects this far outside the picture are still drawn because their shadow may be visible.
const MARGIN: f32 = 14.0;
/// Seconds in which one movement turns into the next.
const FADE: f64 = 0.22;
/// Seconds until the dead begin to sink into the ground, and how long that takes.
const CORPSE_SECONDS: f64 = 45.0;
const SINK_SECONDS: f64 = 12.0;
/// So long after a blow the health bar of a wall stays.
const BEATEN_SECONDS: f64 = 8.0;
const COLLAPSE_SECONDS: f64 = 3.2;
/// How far ruins sink in a second.
const SINKING: f32 = 0.2;

#[derive(Clone, Copy, Debug)]
struct Clip {
    row: f32,
    frames: f32,
    fps: f32,
    loops: bool,
    /// Share of the movement at which the stroke falls.
    hit: f32,
    /// Speed over ground that the feet are made for.
    stride: f32,
}

struct Layer {
    multimesh: Gd<MultiMesh>,
    buffer: Vec<f32>,
    /// Whether its shape is there. The finest ones are only fetched when somebody comes close, and may go again.
    filled: bool,
    wanted: bool,
    ordered: bool,
    bytes: usize,
    /// Picture in which it was needed the last time.
    used: u64,
}

struct Model {
    name: String,
    layers: Vec<Layer>,
    /// Far end of every level of detail. With an end for the last level too the model vanishes behind it.
    distances: Vec<f32>,
    outline: Option<Gd<Material>>,
    /// Coarse version that throws the shadow.
    shadow: Option<Layer>,
    shadow_level: usize,
    /// The same shape for those who are hidden behind something, made when it is needed for the first time.
    behind: Option<Layer>,
    radius: f32,
    height: f32,
    /// Fires, smoke and the like that belong to it.
    effects: Vec<effects::Attached>,
    /// Places on its walls and roofs where it burns when it is damaged.
    spots: Vec<Vector3>,
}

/// How everything with the same actor looks.
#[derive(Clone, Debug, Default)]
struct Look {
    models: Vec<usize>,
    /// Clips for every act, and those for walking with a load.
    clips: Vec<Vec<usize>>,
    carrying: Vec<Vec<usize>>,
    /// Ways to move forward, of which the one that fits the speed is taken: walk, trot, gallop.
    gaits: Vec<usize>,
    /// Movements for places in a formation, standing and walking.
    postures: HashMap<String, [Option<usize>; 2]>,
    death: Vec<usize>,
    /// Parts shown always, during an act and with a load, one bit each.
    parts: u32,
    act_parts: Vec<u32>,
    load_parts: Vec<u32>,
    /// Parts of which every individual gets only one, for example different helmets.
    choices: Vec<Vec<u32>>,
    scale: f32,
    scale_spread: f32,
    animated: bool,
    /// Turns the model to the four directions at random, for rocks and bushes.
    turns_freely: bool,
    /// What it stirs up when it is fast.
    dust: f32,
}

/// What the display remembers about an object.
#[derive(Clone, Copy, Debug)]
struct Pose {
    clip: usize,
    former: usize,
    /// Position in the former movement when the new one began, and when that was.
    former_row: f32,
    changed: f64,
    act: Act,
    load: u8,
    /// Slowly follows the state of the simulation.
    progress: f32,
    seen: u64,
    open: f32,
    /// How much of the scaffold stands; stays for a moment when the building is finished.
    scaffold: f32,
    /// Whether somebody works at it.
    busy: f32,
}

struct Corpse {
    look: usize,
    model: usize,
    place: [f32; 3],
    turn: f32,
    colour: Color,
    id: Id,
    died: f64,
    building: bool,
    clip: usize,
    row: f32,
    parts: u32,
    lean: Lean,
    height: f32,
}

/// Something that only decorates the map.
struct Ornament {
    look: usize,
    place: [f32; 3],
    turn: f32,
    id: u32,
    floats: bool,
}

/// Where something was drawn, to find it under the mouse.
#[derive(Clone, Copy)]
struct Spot {
    id: Id,
    owner: u8,
    place: Vector3,
    turn: f32,
    half: Vector2,
    height: f32,
    round: bool,
    moves: bool,
}

/// Something that can be heard in the moment: a blow, a chop, a step.
struct Stroke {
    sort: u16,
    act: Act,
    ore: bool,
    id: Id,
    place: Vector3,
    /// From the ear.
    distance: f32,
}

/// As many strokes are remembered between two questions.
const MOST_STROKES: usize = 24;

#[derive(GodotClass)]
#[class(init, base = Node3D)]
pub struct Stage {
    models: Vec<Model>,
    model_names: HashMap<String, usize>,
    clips: Vec<Clip>,
    clip_names: HashMap<String, usize>,
    looks: Vec<Look>,
    look_names: HashMap<String, usize>,
    sites: sites::Sites,
    effects: effects::Effects,
    wakes: wakes::Wakes,
    /// Look of every sort in the frame, filled when it is needed.
    sort_looks: Vec<Option<usize>>,
    /// Actors that the display has to provide, with size and kind of what looks like that.
    missing: BTreeMap<String, Option<(Vector2, f32, bool, String)>>,
    asked: HashSet<String>,
    poses: HashMap<Id, Pose>,
    corpses: Vec<Corpse>,
    /// What fallen buildings have left behind, and when that was.
    ruins: Vec<(Ruin, f64)>,
    felled: Vec<felled::Felled>,
    /// Where trees have begun to fall and nobody has heard it yet.
    creaks: Vec<Vector3>,
    ornaments: Vec<Ornament>,
    spots: Vec<Spot>,
    pub(crate) colours: Vec<Color>,
    pub(crate) map: Option<Arc<Map>>,
    water: f32,
    wear: Wear,
    /// Buildings whose surroundings are trampled already.
    grounded: HashSet<Id>,
    wear_shown: u64,
    frame: Frame,
    /// Seconds since the current turn began, and the speed of the match.
    elapsed: f64,
    drawn_frames: u64,
    selected: HashMap<Id, f64>,
    hovered: HashSet<Id>,
    rings: Vec<Option<Gd<MultiMesh>>>,
    bars: Option<Gd<MultiMesh>>,
    /// Health of hurt walls, and when it became less.
    beaten: HashMap<Id, (f32, f64)>,
    /// The same of everybody who is hurt, for the minimap.
    pub(crate) hit: HashMap<Id, (f32, f64)>,
    /// Health bars: 0 for the selection, 1 for everybody who is hurt, 2 for all.
    #[var]
    bar_mode: i64,
    /// Whether the rank and the experience of soldiers stand above them.
    #[var]
    bar_rank: bool,
    #[var]
    bar_experience: bool,
    /// Shows all buildings as damaged as this, to look at the damage. 0 for the truth.
    #[var]
    pretended_health: f32,
    #[var]
    most_corpses: i64,
    /// How much smoke, fire and dust there is, from 0 to 1.
    #[var]
    particles: f32,
    /// Leave out everything that only decorates the map.
    #[var]
    bare: bool,
    /// Whether units behind buildings and trees show through as outlines.
    #[var]
    silhouettes: bool,
    /// What draws the outlines, for the material of each skeleton.
    outlines: HashMap<InstanceId, Gd<Material>>,
    hidden: hidden::Hidden,
    #[var]
    detail: f32,
    /// Where the player listens and how far that reaches.
    #[var]
    ear: Vector3,
    #[var]
    hearing: f32,
    strokes: Vec<Stroke>,
    drawn_at: f64,
    landed_at: f64,
    base: Base<Node3D>,
}

/// The same number for the same object, evenly spread between 0 and 1.
pub(crate) fn chance(id: u32, salt: u32) -> f32 {
    let mut x = id.wrapping_mul(0x9E37_79B9) ^ salt.wrapping_mul(0x85EB_CA6B);
    x = (x ^ (x >> 15)).wrapping_mul(0x2C1B_3C6D);
    x = (x ^ (x >> 12)).wrapping_mul(0x297A_2D39);
    ((x ^ (x >> 15)) >> 8) as f32 / 16_777_216.0
}

/// Which of its looks an object has.
pub fn look_of(id: Id, looks: usize) -> usize {
    (chance(id, 2) * looks as f32) as usize
}

fn pick(list: &[usize], id: u32, salt: u32) -> Option<usize> {
    list.get((chance(id, salt) * list.len() as f32) as usize).copied()
}

fn mix(a: f32, b: f32, t: f32) -> f32 {
    a + (b - a) * t
}

/// The shorter way between two angles.
fn mix_angle(a: f32, b: f32, t: f32) -> f32 {
    a + ((b - a + PI).rem_euclid(TAU) - PI) * t
}

struct View {
    eye: Vector3,
    planes: Vec<Plane>,
    detail: f32,
    /// Number of the picture.
    number: u64,
}

impl View {
    fn sees(&self, place: Vector3, radius: f32) -> bool {
        self.planes.iter().all(|p| p.distance_to(place) <= radius)
    }
}

impl Model {
    fn draw(&mut self, view: &View, place: Vector3, basis: &Basis, colour: Color, values: [f32; 4]) {
        if self.layers.is_empty() {
            return;
        }
        let distance = view.eye.distance_to(place) / view.detail;
        let level = self.distances.iter().position(|far| distance < *far).unwrap_or(self.distances.len());
        if level >= self.layers.len() && self.distances.len() >= self.layers.len() {
            return;
        }
        let mut level = level.min(self.layers.len() - 1);
        self.layers[level].used = view.number;
        if !self.layers[level].filled {
            self.layers[level].wanted = true;
            // Until it is there a coarser one has to do, or a finer one.
            let other = (level + 1..self.layers.len()).chain((0..level).rev()).find(|l| self.layers[*l].filled);
            let Some(other) = other else { return };
            level = other;
        }
        let rows = basis.rows;
        let data = [
            rows[0].x, rows[0].y, rows[0].z, place.x, //
            rows[1].x, rows[1].y, rows[1].z, place.y, //
            rows[2].x, rows[2].y, rows[2].z, place.z, //
            colour.r, colour.g, colour.b, colour.a, //
            values[0], values[1], values[2], values[3],
        ];
        self.layers[level].buffer.extend_from_slice(&data);
        if let Some(shadow) = self.shadow.as_mut().filter(|s| s.filled) {
            shadow.buffer.extend_from_slice(&data);
        }
    }
}

impl Layer {
    fn upload(&mut self) {
        let count = self.buffer.len() / STRIDE;
        // The buffer always has to match the full size, so grow in steps and hide the rest.
        if (self.multimesh.get_instance_count() as usize) < count {
            self.multimesh.set_instance_count((count + count / 4).next_multiple_of(32) as i32);
        }
        let all = self.multimesh.get_instance_count() as usize;
        if count > 0 {
            self.buffer.resize(all * STRIDE, 0.0);
            self.multimesh.set_buffer(&PackedFloat32Array::from(self.buffer.as_slice()));
        }
        if self.multimesh.get_visible_instance_count() != count as i32 {
            self.multimesh.set_visible_instance_count(count as i32);
        }
        self.buffer.clear();
    }
}

impl Clip {
    fn row_at(&self, position: f32) -> f32 {
        // The last frame of a movement that repeats is the same as the first one and stays out.
        let frames = if self.loops { position.rem_euclid(self.frames) } else { position.clamp(0.0, self.frames - 1.0) };
        self.row + frames
    }
}

impl Stage {
    fn layer(&mut self, mesh: Option<&Gd<Mesh>>, material: Option<&Gd<Material>>, shadow: ShadowCastingSetting) -> Layer {
        let mut multimesh = MultiMesh::new_gd();
        multimesh.set_transform_format(TransformFormat::TRANSFORM_3D);
        multimesh.set_use_colors(true);
        multimesh.set_use_custom_data(true);
        if let Some(mesh) = mesh {
            multimesh.set_mesh(mesh);
        }
        multimesh.set_visible_instance_count(0);
        let mut node = MultiMeshInstance3D::new_alloc();
        node.set_multimesh(&multimesh);
        if let Some(material) = material {
            node.set_material_override(material);
        }
        node.set_cast_shadows_setting(shadow);
        // What is outside of the picture has been sorted out before.
        node.set_custom_aabb(Aabb::new(Vector3::new(-1e4, -1e3, -1e4), Vector3::new(2e4, 2e3, 2e4)));
        self.base_mut().add_child(&node);
        Layer { multimesh, buffer: Vec::new(), filled: mesh.is_some(), wanted: false, ordered: false, bytes: 0, used: 0 }
    }

    fn put_model(&mut self, name: &GString, meshes: &[Option<Gd<Mesh>>], material: Option<&Gd<Material>>, options: &VarDictionary) {
        let shadow_level = number(options, "shadow", meshes.len() as f32 - 1.0) as i64;
        let layers: Vec<Layer> = meshes.iter().map(|m| self.layer(m.as_ref(), material, ShadowCastingSetting::OFF)).collect();
        let shadow = (shadow_level >= 0).then(|| self.layer(meshes[shadow_level as usize].as_ref(), material, ShadowCastingSetting::SHADOWS_ONLY));
        let distances = options.get("distances").and_then(|v| v.try_to::<PackedFloat32Array>().ok()).map(|a| a.to_vec()).unwrap_or_default();
        let outline = material.filter(|_| shadow.is_some()).and_then(|m| self.outlines.get(&m.instance_id())).cloned();
        let model = Model { name: name.to_string(), layers, distances, outline, shadow, shadow_level: shadow_level.max(0) as usize, behind: None, radius: number(options, "radius", 5.0), height: number(options, "height", 5.0), effects: self.attach(options.get("effects")), spots: options.get("spots").and_then(|v| v.try_to::<PackedVector3Array>().ok()).map(|s| s.to_vec()).unwrap_or_default() };
        self.model_names.insert(name.to_string(), self.models.len());
        self.models.push(model);
    }

    fn look_of(&mut self, actor: &str) -> Option<usize> {
        if let Some(&look) = self.look_names.get(actor) {
            return Some(look);
        }
        if self.asked.insert(actor.to_owned()) {
            let sort = self.frame.sorts.iter().find(|s| s.actor == actor);
            let size = |s: &Sort| match s.footprint {
                Shape::Circle(radius) => Vector2::ONE * radius.to_f32(),
                Shape::Square(width, depth) => Vector2::new(width.to_f32() / 2.0, depth.to_f32() / 2.0),
            };
            self.missing.insert(actor.to_owned(), sort.map(|s| (size(s), s.height, s.moves, s.kind.clone())));
        }
        None
    }

    fn height_at(&self, x: f32, z: f32) -> f32 {
        self.map.as_ref().map_or(0.0, |m| m.height_at(x, z))
    }

    /// Orientation on the ground. Models look to the south of the map when their angle is zero.
    fn basis(&self, x: f32, z: f32, turn: f32, lean: Lean, scale: f32) -> Basis {
        let turned = Basis::from_axis_angle(Vector3::UP, -(turn + PI));
        let basis = if lean == Lean::Upright {
            turned
        } else {
            const STEP: f32 = 1.5;
            let east = (self.height_at(x + STEP, z) - self.height_at(x - STEP, z)) / (2.0 * STEP);
            let north = (self.height_at(x, z + STEP) - self.height_at(x, z - STEP)) / (2.0 * STEP);
            let mut up = Vector3::new(-east, 1.0, north);
            let side = turned.col_a();
            if lean == Lean::Pitch {
                up -= side * up.dot(side);
            }
            let up = up.normalized();
            let forward = side.cross(up).normalized();
            Basis::from_cols(up.cross(forward).normalized(), up, forward)
        };
        basis.scaled(Vector3::ONE * scale)
    }

    fn parts(&self, look: &Look, id: Id, act: Act, load: u8) -> u32 {
        let chosen = look.choices.iter().enumerate().fold(0, |all, (i, options)| all | options.get((chance(id, 50 + i as u32) * options.len() as f32) as usize).copied().unwrap_or(0));
        if load > 0 && matches!(act, Act::Idle | Act::Walk | Act::Run) && let Some(&carried) = look.load_parts.get(usize::from(load)).filter(|l| **l != 0) {
            // Whoever carries something home has put the weapons away.
            return look.parts | chosen | carried;
        }
        let own = look.act_parts.get(act as usize).copied().unwrap_or(0);
        look.parts | chosen | if own != 0 { own } else { look.act_parts.first().copied().unwrap_or(0) }
    }

    /// Movement for what somebody does.
    fn clip_for(&self, look: &Look, shown: &Shown) -> Option<usize> {
        if shown.flags & flags::CARCASS != 0 {
            return pick(&look.death, shown.looks, 17);
        }
        if shown.posture > 0 && matches!(shown.act, Act::Idle | Act::Walk | Act::Ready) && let Some(clips) = self.frame.postures.get(usize::from(shown.posture) - 1).and_then(|p| look.postures.get(p)) && let Some(clip) = clips[usize::from(shown.act == Act::Walk)] {
            return Some(clip);
        }
        if shown.load > 0 && matches!(shown.act, Act::Walk | Act::Run | Act::Idle) && let Some(clip) = look.carrying.get(usize::from(shown.load)).and_then(|c| pick(c, shown.looks, 3)) && shown.act != Act::Idle {
            return Some(clip);
        }
        if matches!(shown.act, Act::Walk | Act::Run) && !look.gaits.is_empty() {
            let speed = (shown.speed / look.scale).max(0.1);
            let strangeness = |clip: &usize| (self.clips[*clip].stride.max(0.1) / speed).ln().abs();
            return look.gaits.iter().copied().min_by(|a, b| strangeness(a).total_cmp(&strangeness(b)));
        }
        let own = look.clips.get(shown.act as usize).and_then(|c| pick(c, shown.looks, 1 + (shown.since * 5.0) as u32));
        own.or_else(|| look.clips.first().and_then(|c| pick(c, shown.looks, 1)))
    }

    fn position(&self, clip: &Clip, scale: f32, shown: &Shown, now: f64) -> f32 {
        if shown.interval > 0.0 {
            let phase = f64::from(clip.hit) - (shown.beat - now) / f64::from(shown.interval);
            return (phase.rem_euclid(1.0) * f64::from(clip.frames)) as f32;
        }
        let rate = if clip.stride > 0.0 && shown.speed > 0.1 { shown.speed / (clip.stride * scale) } else { 1.0 };
        let offset = if clip.loops { f64::from(chance(shown.id, 7) * clip.frames) } else { 0.0 };
        ((now - shown.since) * f64::from(clip.fps * rate) + offset).rem_euclid(1e6) as f32
    }

    /// Whether a blow or step falls between two moments.
    fn strikes(clip: &Clip, scale: f32, shown: &Shown, before: f64, now: f64) -> bool {
        let count = |at: f64| {
            if shown.interval > 0.0 {
                return ((at - shown.beat) / f64::from(shown.interval)).floor();
            }
            let moves = clip.stride > 0.0 && shown.speed > 0.1;
            let rate = if moves { shown.speed / (clip.stride * scale) } else { 1.0 };
            let rounds = (at - shown.since) * f64::from(clip.fps * rate) / f64::from(clip.frames.max(1.0)) + if clip.loops { f64::from(chance(shown.id, 7)) } else { 0.0 };
            // Two steps for every round of the feet.
            if moves { (rounds * 2.0).floor() } else { (rounds - f64::from(clip.hit)).floor() }
        };
        count(before) != count(now)
    }

    fn listen(&mut self, object: &Shown, place: Vector3, scale: f32, animated: bool, before: f64, now: f64) {
        if !matches!(object.act, Act::Walk | Act::Run | Act::Melee | Act::Ranged | Act::Slaughter | Act::Wood | Act::Grain | Act::Fruit | Act::Meat | Act::Fish | Act::Mine | Act::Ruins | Act::Build | Act::Heal) {
            return;
        }
        let distance = place.distance_to(self.ear);
        if distance > self.hearing || now - before > 0.5 || now <= before {
            return;
        }
        let strikes = if animated {
            self.poses.get(&object.id).and_then(|p| self.clips.get(p.clip)).is_some_and(|clip| Self::strikes(clip, scale, object, before, now))
        } else {
            // Wheels have no steps, they are heard now and then.
            let round = |at: f64| (at / 1.9 + f64::from(chance(object.id, 7))).floor();
            matches!(object.act, Act::Walk | Act::Run) && round(before) != round(now) || object.interval > 0.0 && ((before - object.beat) / f64::from(object.interval)).floor() != ((now - object.beat) / f64::from(object.interval)).floor()
        };
        if !strikes {
            return;
        }
        let at = self.strokes.partition_point(|s| s.distance <= distance);
        if at < MOST_STROKES {
            self.strokes.insert(at, Stroke { sort: object.sort, act: object.act, ore: object.flags & flags::ORE != 0, id: object.id, place, distance });
            self.strokes.truncate(MOST_STROKES);
        }
    }

    /// Two rows of the texture with all poses, and how much of the second.
    fn pose(&mut self, look: usize, shown: &Shown, now: f64) -> ([f32; 3], u32) {
        let look = &self.looks[look];
        let parts = self.parts(look, shown.looks, shown.act, shown.load);
        let Some(clip) = self.clip_for(look, shown) else { return ([0.0; 3], parts) };
        let row = self.clips[clip].row_at(self.position(&self.clips[clip], look.scale, shown, now));
        let number = self.drawn_frames;
        let pose = self.poses.entry(shown.id).or_insert(Pose { clip, former: clip, former_row: row, changed: -1.0, act: shown.act, load: shown.load, progress: shown.progress, seen: number, open: 0.0, scaffold: 0.0, busy: 0.0 });
        if pose.clip != clip {
            // Where the last movement was a moment ago; it is held until the new one has taken over.
            pose.former = pose.clip;
            pose.changed = now;
            pose.clip = clip;
        }
        pose.act = shown.act;
        pose.load = shown.load;
        pose.seen = number;
        let faded = ((now - pose.changed) / FADE).clamp(0.0, 1.0) as f32;
        if faded >= 1.0 {
            pose.former_row = row;
        }
        ([row, pose.former_row, 1.0 - faded], parts)
    }

    fn draw_objects(&mut self, view: &View, now: f64) {
        let t = (self.elapsed / TURN_SECONDS).clamp(0.0, 1.0) as f32;
        let shown = std::mem::take(&mut self.frame.shown);
        let sorts = self.frame.sorts.clone();
        self.sort_looks.resize(sorts.len(), None);
        let number = self.drawn_frames;
        let before = std::mem::replace(&mut self.drawn_at, now);
        for object in &shown {
            let sort = &sorts[usize::from(object.sort)];
            let mut object = *object;
            if self.pretended_health > 0.0 && !sort.moves && sort.solid {
                object.health = object.health.min(self.pretended_health);
            }
            let object = &object;
            let look = match self.sort_looks[usize::from(object.sort)] {
                Some(look) => look,
                None => {
                    let Some(look) = self.look_of(&sort.actor) else { continue };
                    self.sort_looks[usize::from(object.sort)] = Some(look);
                    look
                }
            };
            let (x, z) = (mix(object.from[0], object.to[0], t), mix(object.from[2], object.to[2], t));
            let mut y = mix(object.from[1], object.to[1], t);
            if sort.moves && object.flags & flags::ON_TURRET == 0 && object.speed > 0.0 {
                // The ground between two places is not straight.
                let above = object.to[1] - self.height_at(object.to[0], object.to[2]);
                if above.abs() < 0.05 {
                    y = self.height_at(x, z);
                }
            }
            let place = Vector3::new(x, y, -z);
            let turn = mix_angle(object.turn_from, object.turn_to, t);
            let (half, round) = plan(sort);
            let Some(model) = pick(&self.looks[look].models, object.looks, 2) else { continue };
            let radius = self.models[model].radius;
            if !view.sees(place + Vector3::UP * self.models[model].height * 0.5, radius + MARGIN) {
                continue;
            }
            if sort.solid {
                self.spots.push(Spot { id: object.id, owner: object.owner, place, turn, half, height: sort.height.max(1.0), round, moves: sort.moves });
            }
            let spec = &self.looks[look];
            let scale = spec.scale * (1.0 + (chance(object.looks, 9) - 0.5) * spec.scale_spread);
            let turn = if spec.turns_freely { chance(object.looks, 11) * TAU } else { turn };
            let basis = self.basis(x, z, turn, if object.flags & flags::ON_TURRET != 0 { Lean::Upright } else { sort.lean }, scale);
            let mut colour = self.colours.get(usize::from(object.owner)).copied().unwrap_or(Color::WHITE);
            let animated = spec.animated;
            let (mut scaffold, mut busy) = (0.0, 0.0);
            let mut values = if animated {
                let (rows, parts) = self.pose(look, object, now);
                colour.a = object.health;
                [rows[0], rows[1], rows[2], parts as f32]
            } else {
                let goal = if object.flags & flags::SITE != 0 { object.progress } else { 1.0 };
                let open = f32::from(u8::from(object.flags & flags::OPEN != 0));
                let pose = self.poses.entry(object.id).or_insert(Pose { clip: 0, former: 0, former_row: 0.0, changed: 0.0, act: object.act, load: 0, progress: goal, seen: number, open, scaffold: 0.0, busy: 0.0 });
                pose.busy = (pose.busy + if goal - pose.progress > 0.0015 { 0.08 } else { -0.02 }).clamp(0.0, 1.0);
                pose.progress = if (pose.progress - goal).abs() > 0.5 { goal } else { mix(pose.progress, goal, 0.06) };
                pose.progress = if (pose.progress - goal).abs() < 0.002 { goal } else { pose.progress };
                let builds = object.flags & flags::SITE != 0 && (object.flags & flags::SITE_BEGUN != 0 || object.progress > 0.03);
                pose.scaffold = (pose.scaffold + if builds { 0.05 } else { -0.03 }).clamp(0.0, 1.0);
                scaffold = pose.scaffold;
                busy = pose.busy;
                pose.open = mix(pose.open, open, 0.08);
                pose.seen = number;
                colour.a = pose.progress;
                [chance(object.looks, 13), object.health, if object.fill < 1.0 { object.fill } else { pose.open }, f32::from(object.flags)]
            };
            if sort.moves {
                self.listen(object, place, scale, animated, before, now);
                self.stir(object, look, place, turn, half, before, now);
            }
            if !self.models[model].effects.is_empty() && object.flags & (flags::SITE | flags::FOGGED | flags::CARCASS) == 0 {
                let attached = std::mem::take(&mut self.models[model].effects);
                let working = object.flags & flags::BUSY != 0;
                self.show_attached(view, &attached, place, &basis, half, object.id, working, object.speed > 0.1, now);
                self.models[model].effects = attached;
            }
            if object.flags & flags::BURNING != 0 && object.flags & flags::FOGGED == 0 && let Some(effect) = self.effect(if half.x.max(half.y) > 3.0 { "burning.deck" } else { "burning" }) {
                // Whoever was hit by fire carries it along: a person all over, ships and engines on their deck, a building in several places.
                let long = half.x.max(half.y);
                let (size, spots) = if !sort.moves {
                    (1.0, self.models[model].spots.iter().take(3).copied().collect())
                } else if long > 3.0 {
                    let deck = sort.height * 0.6;
                    let along = |share: f32, i: u32| if half.y >= half.x { Vector3::new((chance(object.id, i) - 0.5) * half.x * 0.7, deck, share * half.y) } else { Vector3::new(share * half.x, deck, (chance(object.id, i) - 0.5) * half.y * 0.7) };
                    ((long * 0.12).clamp(0.8, 1.5), vec![along(-0.5, 21), along(0.05, 22), along(0.55, 23)])
                } else {
                    (long.clamp(1.0, 1.5), vec![Vector3::ZERO])
                };
                for (i, spot) in spots.into_iter().enumerate() {
                    let source = effects::Source { effect, place: place + basis * spot, basis: Basis::IDENTITY, size, half, seed: object.id ^ (i as u32 * 977), strength: 1.0 };
                    self.show_effect(view, &source, f64::NEG_INFINITY, f64::INFINITY, now);
                }
            }
            if animated {
                self.models[model].draw(view, place, &basis, colour, values);
                if self.silhouettes && sort.moves && self.models[model].outline.is_some() {
                    self.hidden.add_unit(model, place, &basis, colour, values);
                }
                continue;
            }
            let height = self.models[model].height * scale;
            if object.flags & (flags::SITE | flags::FOGGED) == 0 && object.health < 0.999 && !self.models[model].spots.is_empty() {
                self.show_damage(view, model, place, &basis, half, object.id, object.health, now);
            }
            if busy > 0.0 && let Some(effect) = self.effect("construction") {
                let source = effects::Source { effect, place, basis: Basis::from_axis_angle(Vector3::UP, -(turn + PI)), size: 1.0, half, seed: object.id, strength: busy };
                self.show_effect(view, &source, f64::NEG_INFINITY, f64::INFINITY, now);
            }
            if object.flags & flags::SITE != 0 || scaffold > 0.0 {
                self.draw_site(view, &sites::Site { id: object.id, place, turn, half, round, height, progress: colour.a, scaffold, open: object.flags & flags::SITE != 0, colour, now });
            }
            if colour.a >= 1.0 && object.flags & flags::SITE == 0 {
                self.models[model].draw(view, place, &basis, colour, values);
            } else if let Some(growing) = self.growing(model) {
                // Its walls grow layer by layer.
                values[2] = (colour.a * self.models[model].height).max(0.3);
                self.models[growing].draw(view, place, &basis, colour, values);
            } else {
                self.models[model].draw(view, place - Vector3::UP * (1.0 - colour.a) * height, &basis, colour, values);
            }
        }
        self.frame.shown = shown;
    }

    fn draw_ornaments(&mut self, view: &View, now: f64) {
        let ornaments = std::mem::take(&mut self.ornaments);
        for ornament in &ornaments {
            let [x, y, z] = ornament.place;
            let place = Vector3::new(x, if ornament.floats { y.max(self.water) } else { y }, -z);
            let Some(model) = pick(&self.looks[ornament.look].models, ornament.id, 2) else { continue };
            if !self.models[model].effects.is_empty() {
                let attached = std::mem::take(&mut self.models[model].effects);
                let basis = Basis::from_axis_angle(Vector3::UP, -(ornament.turn + PI));
                self.show_attached(view, &attached, place, &basis, Vector2::ONE, ornament.id, true, false, now);
                self.models[model].effects = attached;
            }
            let look = &self.looks[ornament.look];
            if !view.sees(place, self.models[model].radius + MARGIN) {
                continue;
            }
            let scale = look.scale * (1.0 + (chance(ornament.id, 9) - 0.5) * look.scale_spread);
            let basis = Basis::from_axis_angle(Vector3::UP, -(ornament.turn + PI)).scaled(Vector3::ONE * scale);
            self.models[model].draw(view, place, &basis, Color::WHITE, [chance(ornament.id, 13), 1.0, 1.0, 0.0]);
        }
        self.ornaments = ornaments;
    }

    fn draw_corpses(&mut self, view: &View, now: f64) {
        let most = self.most_corpses.max(0) as usize;
        if self.corpses.len() > most {
            let surplus = self.corpses.len() - most;
            self.corpses.drain(..surplus);
        }
        self.corpses.retain(|c| now - c.died < if c.building { COLLAPSE_SECONDS } else { CORPSE_SECONDS + SINK_SECONDS });
        let corpses = std::mem::take(&mut self.corpses);
        for corpse in &corpses {
            let age = now - corpse.died;
            let [x, mut y, z] = corpse.place;
            let look = &self.looks[corpse.look];
            let mut basis = self.basis(x, z, corpse.turn, corpse.lean, look.scale * (1.0 + (chance(corpse.id, 9) - 0.5) * look.scale_spread));
            let values = if corpse.building {
                // It sinks faster and faster and shakes a little.
                let share = (age / COLLAPSE_SECONDS) as f32;
                y -= share * share * corpse.height * 1.1;
                basis = basis * Basis::from_axis_angle(Vector3::RIGHT, (age as f32 * 23.0).sin() * 0.012 * share);
                [chance(corpse.id, 13), 0.0, 1.0, 0.0]
            } else {
                y -= ((age - CORPSE_SECONDS) / SINK_SECONDS).max(0.0) as f32 * 1.6;
                let clip = self.clips[corpse.clip];
                let row = clip.row_at(age as f32 * clip.fps);
                [row, corpse.row, 1.0 - (age / FADE).clamp(0.0, 1.0) as f32, corpse.parts as f32]
            };
            let place = Vector3::new(x, y, -z);
            if view.sees(place, self.models[corpse.model].radius + MARGIN) {
                self.models[corpse.model].draw(view, place, &basis, corpse.colour, values);
            }
        }
        self.corpses = corpses;
    }

    /// Ruins lie where the building was, below its falling walls, until the ground swallows them.
    fn draw_ruins(&mut self, view: &View, now: f64) {
        let mut ruins = std::mem::take(&mut self.ruins);
        ruins.retain(|(ruin, fallen)| {
            let Some(look) = self.look_of(&ruin.actor) else { return true };
            let Some(model) = pick(&self.looks[look].models, ruin.id, 2) else { return false };
            let deep = ((now - fallen) as f32 - ruin.wait).max(0.0) * SINKING;
            let [x, y, z] = ruin.place;
            if self.explored(x, z) {
                let basis = Basis::from_axis_angle(Vector3::UP, -(ruin.turn + PI)).scaled(Vector3::ONE * self.looks[look].scale);
                let mut colour = self.colours.get(usize::from(ruin.owner)).copied().unwrap_or(Color::WHITE);
                colour.a = 1.0;
                let place = Vector3::new(x, y - deep, -z);
                if view.sees(place, self.models[model].radius + MARGIN) {
                    self.models[model].draw(view, place, &basis, colour, [chance(ruin.id, 13), 1.0, 1.0, 0.0]);
                }
            }
            deep <= self.models[model].height.max(1.0)
        });
        self.ruins = ruins;
    }

    /// Whether the player has seen this place before.
    fn explored(&self, x: f32, z: f32) -> bool {
        let sight = &self.frame.sight;
        let (side, Some(map)) = ((sight.len() as f64).sqrt() as usize, &self.map) else { return true };
        if side == 0 {
            return true;
        }
        let tile = |v: f32| ((v / (map.size as f32 * 4.0) * side as f32) as usize).min(side - 1);
        sight[tile(z) * side + tile(x)] > 0
    }

    fn draw_flights(&mut self, view: &View, now: f64) {
        let flights = std::mem::take(&mut self.frame.flights);
        let before = self.landed_at;
        self.landed_at = now;
        for flight in &flights {
            if now < flight.fired || now > flight.hits && before >= flight.hits {
                continue;
            }
            let Some(look) = self.look_of(&flight.actor) else { continue };
            let Some(&model) = self.looks[look].models.first() else { continue };
            if now >= flight.hits {
                let (place, _) = trajectory(flight, flight.hits);
                self.land(model, place, view, (flight.fired * 1000.0) as u32 ^ (flight.from[0] * 64.0) as u32, now);
                continue;
            }
            let (place, speed) = trajectory(flight, now);
            if !view.sees(place, 4.0) {
                continue;
            }
            let forward = speed.normalized();
            let side = Vector3::UP.cross(forward);
            let side = if side.length_squared() < 1e-6 { Vector3::RIGHT } else { side.normalized() };
            let scale = self.looks[look].scale;
            // Thicker than in reality, because nobody could see them otherwise.
            let thick = scale * self.looks[look].scale_spread.max(1.0);
            let basis = Basis::from_cols(side * thick, forward.cross(side) * thick, forward * scale);
            self.models[model].draw(view, place, &basis, Color::WHITE, [0.0, 1.0, 1.0, 1.0]);
            if let Some(&trail) = self.model_names.get("flying.trail") {
                let burns = self.models[model].name.ends_with("_fire");
                let heavy = self.models[model].name.ends_with("boulder");
                let colour = if burns { Color::from_rgba(1.0, 0.55, 0.16, 0.85) } else if heavy { Color::from_rgba(0.85, 0.8, 0.72, 0.35) } else { Color::from_rgba(1.0, 0.98, 0.92, 0.5) };
                let long = (speed.length() * if burns || heavy { 0.12 } else { 0.07 }).clamp(1.0, 12.0) * ((now - flight.fired) / 0.15).clamp(0.05, 1.0) as f32;
                let basis = Basis::from_cols(side, forward * long, forward.cross(side));
                self.models[trail].draw(view, place, &basis, colour, [if heavy { 0.3 } else if burns { 0.12 } else { 0.035 }, 0.0, 0.0, 0.0]);
            }
        }
        self.frame.flights = flights;
    }

    /// Something heavy or burning has hit the ground, a wall or the water.
    fn land(&mut self, model: usize, place: Vector3, view: &View, seed: u32, now: f64) {
        if !view.sees(place, 6.0) {
            return;
        }
        let name = &self.models[model].name;
        let heavy = name.ends_with("boulder");
        let burns = name.ends_with("_fire");
        let bolt = name.ends_with("bolt");
        let wet = place.y < self.water + 0.6 && self.height_at(place.x, -place.z) < self.water - 0.3;
        let what = match (wet, heavy, burns) {
            (true, true, _) => "splash.large",
            (true, ..) => "splash",
            (_, true, _) => "impact",
            (_, _, true) => "impact.fire",
            _ if bolt => "impact.small",
            _ => return,
        };
        let place = if wet { Vector3::new(place.x, self.water, place.z) } else { place };
        self.burst(what, place, Basis::IDENTITY, 1.0, Vector2::ONE, seed, now);
    }

    /// Hooves and wheels raise dust, ships foam.
    fn stir(&mut self, object: &Shown, look: usize, place: Vector3, turn: f32, half: Vector2, before: f64, now: f64) {
        let dust = self.looks[look].dust;
        if dust == 0.0 || object.speed < 0.5 || object.flags & flags::ON_TURRET != 0 || now <= before || now - before > 0.5 {
            return;
        }
        let phase = f64::from(chance(object.id, 77));
        let often = |rate: f64| (now * rate + phase).floor() != (before * rate + phase).floor();
        let facing = Basis::from_axis_angle(Vector3::UP, -(turn + PI));
        let afloat = place.y <= self.water + 0.8 && self.height_at(place.x, -place.z) < self.water - 0.5;
        if dust < 0.0 {
            if afloat {
                let along = facing * Vector3::new(0.0, 0.0, 1.0);
                self.plough(object.id, place + along * (half.y * 0.85), along, object.speed, half, now);
            }
        } else if place.y < self.water - 0.15 {
            if often(3.0) {
                self.burst("splash.feet", Vector3::new(place.x, self.water, place.z), facing, dust, half, object.id, now);
            }
        } else if object.speed > 11.0 && often(4.0) {
            self.burst("dust.hooves", place - facing * Vector3::new(0.0, 0.0, half.y * 0.6), facing, dust, half, object.id, now);
        }
    }

    /// A burning wreck burns on until the water puts it out, and its smoke stays in the air.
    fn go_down(&mut self, model: usize, sort: &Sort, shown: &Shown, place: Vector3, turn: f32, now: f64) {
        let (half, _) = plan(sort);
        if half.x.max(half.y) < 3.0 {
            return;
        }
        let basis = Basis::from_axis_angle(Vector3::UP, -(turn + PI));
        let fires: Vec<(usize, Vector3, f32)> = self.models[model].effects.iter().map(|a| (a.effect, a.place, a.size)).collect();
        let deck = self.effect("burning.deck");
        for (i, (effect, spot, size)) in fires.iter().enumerate() {
            let source = effects::Source { effect: *effect, place: place + basis * *spot, basis: Basis::IDENTITY, size: *size, half, seed: shown.id ^ (i as u32 * 977), strength: 1.0 };
            self.keep_effect(source, now - 8.0, now + 3.0);
        }
        // A fire ship bursts apart and sets everything around it on fire.
        if fires.iter().any(|f| Some(f.0) == deck) {
            for (i, along) in [-0.55, 0.0, 0.55].into_iter().enumerate() {
                let spot = place + basis * Vector3::new(0.0, 1.5, along * half.y);
                self.burst("impact.fire", spot, Basis::IDENTITY, 2.6, half, shown.id ^ (i as u32 * 31), now);
                self.burst("splash.large", spot, Basis::IDENTITY, 1.4, half, shown.id ^ (i as u32 * 57), now);
            }
        } else if shown.flags & flags::BURNING != 0 && let Some(effect) = deck {
            for (i, along) in [-0.5, 0.05, 0.55].into_iter().enumerate() {
                let spot = place + basis * Vector3::new(0.0, sort.height * 0.6, along * half.y);
                let source = effects::Source { effect, place: spot, basis: Basis::IDENTITY, size: (half.y * 0.12).clamp(0.8, 1.5), half, seed: shown.id ^ (i as u32 * 977), strength: 1.0 };
                self.keep_effect(source, now - 8.0, now + 3.5);
            }
        }
    }

    /// Rings on the ground under the selection, and bars and signs above.
    fn draw_marks(&mut self, now: f64) {
        let mut rings: [Vec<f32>; 2] = [Vec::new(), Vec::new()];
        let mut bars: Vec<f32> = Vec::new();
        let sorts = self.frame.sorts.clone();
        let states: HashMap<Id, &Shown> = self.frame.shown.iter().filter(|s| self.bar_mode > 0 || self.selected.contains_key(&s.id) || self.hovered.contains(&s.id)).map(|s| (s.id, s)).collect();
        // Whoever is under an aura shows its sign while the one it comes from is selected.
        let working: HashSet<&str> = states.iter().filter(|(id, _)| self.bar_mode == 2 || self.selected.contains_key(id) || self.hovered.contains(id)).flat_map(|(_, s)| sorts[usize::from(s.sort)].auras.iter().map(String::as_str)).collect();
        for spot in &self.spots {
            let chosen = self.selected.get(&spot.id).copied();
            let hovered = self.hovered.contains(&spot.id);
            let Some(shown) = states.get(&spot.id) else { continue };
            if chosen.is_some() || hovered {
                let colour = self.colours.get(usize::from(spot.owner)).copied().unwrap_or(Color::WHITE);
                let grow = chosen.map_or(1.0, |since| 1.0 + 0.35 * (1.0 - ((now - since) / 0.18).clamp(0.0, 1.0)) as f32);
                let (sin, cos) = (-(spot.turn + PI)).sin_cos();
                let (w, d) = ((spot.half.x + 0.35) * grow, (spot.half.y + 0.35) * grow);
                rings[usize::from(!spot.round)].extend_from_slice(&[
                    cos * w, 0.0, sin * d, spot.place.x, //
                    0.0, 1.0, 0.0, spot.place.y, //
                    -sin * w, 0.0, cos * d, spot.place.z, //
                    colour.r, colour.g, colour.b, if chosen.is_some() { 1.0 } else { 0.5 }, //
                    w, d, 0.0, 0.0,
                ]);
            }
            let sort: &Sort = &sorts[usize::from(shown.sort)];
            let mut hurt = shown.health < 0.999;
            if hurt && sort.wall {
                // Long walls would be a forest of bars; only those that are under attack count.
                let beaten = self.beaten.entry(spot.id).or_insert((shown.health, f64::MIN));
                if shown.health < beaten.0 {
                    beaten.1 = now;
                }
                beaten.0 = shown.health;
                hurt = now - beaten.1 < BEATEN_SECONDS;
            }
            if shown.flags & flags::FOGGED == 0 && (chosen.is_some() || hovered || self.bar_mode == 2 || self.bar_mode == 1 && hurt) {
                self.stack_bars(&mut bars, spot, shown, sort, &working);
            }
        }
        let upload = |multimesh: &mut Option<Gd<MultiMesh>>, mut buffer: Vec<f32>| {
            let Some(multimesh) = multimesh else { return };
            let count = buffer.len() / STRIDE;
            if (multimesh.get_instance_count() as usize) < count {
                multimesh.set_instance_count(count.next_multiple_of(64) as i32);
            }
            if count > 0 {
                buffer.resize(multimesh.get_instance_count() as usize * STRIDE, 0.0);
                multimesh.set_buffer(&PackedFloat32Array::from(buffer.as_slice()));
            }
            multimesh.set_visible_instance_count(count as i32);
        };
        let [round, square] = rings;
        if self.rings.len() == 2 {
            upload(&mut self.rings[0], round);
            upload(&mut self.rings[1], square);
        }
        upload(&mut self.bars, bars);
    }

    /// Everything that stands above one object, from below: experience, packing, change, supply, capture, health, auras and rank.
    fn stack_bars(&self, bars: &mut Vec<f32>, spot: &Spot, shown: &Shown, sort: &Sort, working: &HashSet<&str>) {
        const HIGH: f32 = 0.42;
        let none = Extra::default();
        let extra = self.frame.extras.get(&shown.id).unwrap_or(&none);
        let mut up = 0.0;
        let mut part = |up: f32, aside: f32, from: f32, to: f32, kind: f32, colour: [f32; 4]| bars.extend_from_slice(&[
            up, 0.0, 0.0, spot.place.x, //
            aside, 1.0, 0.0, spot.place.y + sort.bar_height, //
            0.0, 0.0, 1.0, spot.place.z, //
            colour[0], colour[1], colour[2], colour[3], //
            from, to, sort.bar_width, kind,
        ]);
        if self.bar_experience && extra.experience > 0.0 {
            part(up, 0.0, 0.0, 1.0, 2.0, [0.55, 0.62, 0.95, extra.experience]);
            up += HIGH * 0.8;
        }
        for (share, colour) in [(extra.packing, [0.45, 0.72, 0.95]), (extra.upgrade, [0.80, 0.55, 0.95])] {
            if let Some(share) = share {
                part(up, 0.0, 0.0, 1.0, 3.0, [colour[0], colour[1], colour[2], share]);
                up += HIGH * 1.2;
            }
        }
        if let Some(colour) = sort.supply {
            part(up, 0.0, 0.0, 1.0, 3.0, [colour[0], colour[1], colour[2], shown.fill]);
            up += HIGH * 1.2;
        }
        if shown.owner > 0 && !extra.capture.is_empty() {
            let mut from = 0.0;
            for (player, share) in &extra.capture {
                let colour = self.colours.get(usize::from(*player)).copied().unwrap_or(Color::WHITE);
                part(up, 0.0, from, (from + share).min(1.0), 0.0, [colour.r, colour.g, colour.b, 1.0]);
                from += share;
            }
            up += HIGH * 1.2;
        }
        if shown.health > 0.0 && sort.has_health {
            part(up, 0.0, 0.0, 1.0, 1.0, [1.0, 1.0, 1.0, shown.health]);
            up += HIGH * 1.2;
        }
        let mut signs: Vec<u8> = extra.auras.iter().filter(|a| working.contains(&*a.0)).map(|a| a.1).collect();
        signs.sort_unstable();
        signs.dedup();
        for (i, sign) in signs.iter().enumerate() {
            part(up, (i as f32 - (signs.len() - 1) as f32 / 2.0) * 1.2, 0.0, 1.0, 10.0 + f32::from(*sign), [1.0; 4]);
        }
        if !signs.is_empty() {
            up += 1.3;
        }
        if self.bar_rank && sort.has_rank {
            part(up, 0.0, 0.0, 1.0, 10.0 + f32::from(sort.rank.min(2)), [1.0; 4]);
        }
    }

    /// Take over the next picture of the match.
    pub fn present(&mut self, frame: Frame) {
        let now = frame.time;
        if frame.jumped {
            self.corpses.clear();
            self.ruins.clear();
            self.felled.clear();
            self.poses.clear();
        }
        // Whoever has died is no longer in the new picture, but in the last one.
        let last: HashMap<Id, Shown> = if frame.news.iter().any(|n| n.what == "died") { self.frame.shown.iter().map(|s| (s.id, *s)).collect() } else { HashMap::new() };
        for news in frame.news.iter().filter(|n| n.what == "died") {
            let (Some(place), Some(shown)) = (news.place, last.get(&news.id)) else { continue };
            let sort = self.frame.sorts[usize::from(shown.sort)].clone();
            let Some(look) = self.look_of(&sort.actor) else { continue };
            let Some(model) = pick(&self.looks[look].models, shown.looks, 2) else { continue };
            let spec = &self.looks[look];
            let clip = pick(&spec.death, shown.looks, 17);
            if sort.moves && clip.is_none() || news.amount > 0.0 || news.other > 0 {
                continue;
            }
            let row = self.poses.get(&news.id).map_or(0.0, |p| p.former_row);
            let mut colour = self.colours.get(usize::from(news.player)).copied().unwrap_or(Color::WHITE);
            colour.a = 1.0;
            let parts = self.parts(spec, shown.looks, Act::Idle, 0);
            let lean = if sort.moves { Lean::PitchAndRoll } else { sort.lean };
            let y = if sort.moves { self.height_at(place[0], place[2]).max(place[1].min(self.water)) } else { shown.to[1] };
            if !sort.moves {
                let (half, _) = plan(&sort);
                let source = effects::Source { effect: 0, place: Vector3::new(place[0], y, -place[2]), basis: Basis::from_axis_angle(Vector3::UP, -(news.turn + PI)), size: 1.0, half, seed: news.id, strength: 1.0 };
                self.begin_effect("collapse", source, now, now + COLLAPSE_SECONDS * 0.8);
                self.begin_effect("collapse.after", source, now + 1.0, now + 9.0);
            }
            if sort.moves && shown.flags & flags::FOGGED == 0 {
                self.go_down(model, &sort, shown, Vector3::new(place[0], y, -place[2]), news.turn, now);
            }
            self.corpses.push(Corpse { look, model, place: [place[0], y, place[2]], turn: news.turn, colour, id: shown.looks, died: now, building: !sort.moves, clip: clip.unwrap_or(0), row, parts, lean, height: sort.height });
        }
        if !frame.jumped {
            self.watch_trees(&frame.shown, now);
        }
        self.frame = frame;
        self.ruins.extend(std::mem::take(&mut self.frame.ruins).into_iter().map(|r| (r, now)));
        self.elapsed = 0.0;
        self.tread();
        if self.frame.number.is_multiple_of(50) {
            let old = self.drawn_frames.saturating_sub(600);
            self.poses.retain(|_, p| p.seen >= old);
        }
    }

    pub fn use_map(&mut self, map: Arc<Map>, water: f32) {
        self.wear.begin(map.size as f32 * 4.0);
        self.map = Some(map);
        self.water = water;
    }

    /// The same land with other heights, from the editor.
    pub fn exchange_map(&mut self, map: Arc<Map>) {
        self.map = Some(map);
    }

    /// Everybody who walks treads the ground, and so do those who live in a building.
    fn tread(&mut self) {
        let mut wear = std::mem::take(&mut self.wear);
        let first = self.grounded.is_empty();
        for object in &self.frame.shown {
            let sort = &self.frame.sorts[usize::from(object.sort)];
            if sort.moves {
                let [x, y, z] = object.to;
                if object.speed > 0.1 && object.flags & flags::ON_TURRET == 0 && y > self.water && y - self.height_at(x, z) < 0.5 {
                    let size = match sort.footprint {
                        Shape::Circle(radius) => radius.to_f32(),
                        Shape::Square(width, depth) => width.to_f32().min(depth.to_f32()) / 2.0,
                    };
                    wear.step(x, z, (size * 0.8).clamp(0.4, 3.0));
                }
            } else if sort.solid && !self.grounded.contains(&object.id) && sort.actor.starts_with("structures/") {
                self.grounded.insert(object.id);
                if let Shape::Square(width, depth) = sort.footprint && !["field", "paddy", "uffington"].iter().any(|flat| sort.actor.contains(flat)) {
                    wear.build(object.to[0], object.to[2], object.turn_to, width.to_f32() / 2.0, depth.to_f32() / 2.0);
                }
            }
        }
        wear.grow();
        if first {
            wear.settle();
        }
        self.wear = wear;
    }

    pub fn set_elapsed(&mut self, elapsed: f64) {
        self.elapsed = elapsed;
    }

    pub fn sort_of(&self, id: Id) -> Option<(&Shown, &Sort)> {
        let at = self.frame.shown.binary_search_by_key(&id, |s| s.id).ok()?;
        let shown = &self.frame.shown[at];
        Some((shown, &self.frame.sorts[usize::from(shown.sort)]))
    }

    pub fn frame(&self) -> &Frame {
        &self.frame
    }
}

/// Half the size of the ground plan, and whether it is round.
fn plan(sort: &Sort) -> (Vector2, bool) {
    match sort.footprint {
        Shape::Circle(radius) => (Vector2::ONE * radius.to_f32(), true),
        Shape::Square(width, depth) => (Vector2::new(width.to_f32() / 2.0, depth.to_f32() / 2.0), false),
    }
}

/// Place and speed of something that was thrown. It falls so that it hits the goal at the right time.
fn trajectory(flight: &Flight, now: f64) -> (Vector3, Vector3) {
    let whole = (flight.hits - flight.fired).max(0.01) as f32;
    let t = (now - flight.fired) as f32;
    let from = Vector3::new(flight.from[0], flight.from[1], -flight.from[2]);
    let to = Vector3::new(flight.to[0], flight.to[1], -flight.to[2]);
    let level = (to - from) / whole;
    let rise = level.y + flight.gravity * whole / 2.0;
    let place = Vector3::new(from.x + level.x * t, from.y + rise * t - flight.gravity * t * t / 2.0, from.z + level.z * t);
    (place, Vector3::new(level.x, rise - flight.gravity * t, level.z))
}

fn names(value: Option<Variant>) -> Vec<String> {
    let Some(value) = value else { return Vec::new() };
    if let Ok(list) = value.try_to::<PackedStringArray>() {
        return list.as_slice().iter().map(ToString::to_string).collect();
    }
    value.try_to::<VarArray>().map(|a| a.iter_shared().map(|v| v.to_string()).collect()).unwrap_or_else(|_| vec![value.to_string()])
}

fn number(options: &VarDictionary, name: &str, usual: f32) -> f32 {
    options.get(name).map_or(usual, |v| v.try_to::<f32>().or_else(|_| v.try_to::<i64>().map(|i| i as f32)).unwrap_or(usual))
}

fn bits(value: Option<Variant>) -> u32 {
    value.map_or(0, |v| v.try_to::<i64>().or_else(|_| v.try_to::<f64>().map(|f| f as i64)).unwrap_or(0) as u32)
}

#[godot_api]
impl Stage {
    /// What draws the outlines of all models with this material when they are behind something.
    #[func]
    fn set_outline(&mut self, material: Gd<Material>, outline: Gd<Material>) {
        self.outlines.insert(material.instance_id(), outline);
    }

    /// Add a model with its levels of detail. `options`: `distances`, `radius`, `height`, `shadow` (level or -1).
    #[func]
    fn add_model(&mut self, name: GString, meshes: Array<Gd<Mesh>>, material: Option<Gd<Material>>, options: VarDictionary) {
        let meshes: Vec<Option<Gd<Mesh>>> = meshes.iter_shared().map(Some).collect();
        self.put_model(&name, &meshes, material.as_ref(), &options);
    }

    /// The same for a model whose levels are brought one after the other with `fill`.
    #[func]
    fn add_empty_model(&mut self, name: GString, levels: i64, material: Option<Gd<Material>>, options: VarDictionary) {
        self.put_model(&name, &vec![None; levels as usize], material.as_ref(), &options);
    }

    /// A level of a model is ready.
    #[func]
    fn fill(&mut self, name: GString, level: i64, mesh: Gd<Mesh>, bytes: i64) {
        let Some(&model) = self.model_names.get(&name.to_string()) else { return };
        let (model, level, now) = (&mut self.models[model], level as usize, self.drawn_frames);
        let coarse = model.shadow.iter_mut().chain(&mut model.behind).filter(|_| model.shadow_level == level);
        for layer in model.layers.get_mut(level).into_iter().chain(coarse) {
            layer.multimesh.set_mesh(&mesh);
            (layer.filled, layer.bytes, layer.used) = (true, bytes as usize, now);
        }
    }

    /// This level of a model is being made already.
    #[func]
    fn expect(&mut self, name: GString, level: i64) {
        if let Some(layer) = self.model_names.get(&name.to_string()).and_then(|m| self.models[*m].layers.get_mut(level as usize)) {
            layer.ordered = true;
        }
    }

    /// Levels that somebody has needed since the last question and that are not there yet, as `name|level`.
    #[func]
    fn take_wanted(&mut self) -> PackedStringArray {
        let mut wanted = PackedStringArray::new();
        for model in &mut self.models {
            for (level, layer) in model.layers.iter_mut().enumerate().filter(|(_, l)| l.wanted) {
                layer.wanted = false;
                if !layer.filled && !layer.ordered {
                    layer.ordered = true;
                    wanted.push(&GString::from(&format!("{}|{level}", model.name)));
                }
            }
        }
        wanted
    }

    /// Give the finest levels away that nobody has needed for the longest time, until the others fit into so many bytes.
    #[func]
    fn tidy(&mut self, most: i64) -> i64 {
        let now = self.drawn_frames;
        let mut fine: Vec<(u64, usize, usize)> = self.models.iter().enumerate().filter(|(_, m)| m.layers.len() > 1 && m.layers[0].filled && m.layers[0].bytes > 0).map(|(i, m)| (m.layers[0].used, i, m.layers[0].bytes)).collect();
        let mut all: usize = fine.iter().map(|f| f.2).sum();
        fine.sort_unstable();
        for (used, model, bytes) in fine {
            if all as i64 <= most || used + 300 > now {
                break;
            }
            let layer = &mut self.models[model].layers[0];
            layer.multimesh.set_visible_instance_count(0);
            layer.multimesh.set_mesh(Gd::null_arg());
            (layer.filled, layer.ordered) = (false, false);
            all -= bytes;
        }
        all as i64
    }

    #[func]
    fn has_model(&self, name: GString) -> bool {
        self.model_names.contains_key(&name.to_string())
    }

    /// Add a movement: first row in the texture, number of frames, frames per second.
    #[func]
    fn add_clip(&mut self, name: GString, row: i64, frames: i64, fps: f32, loops: bool, hit: f32, stride: f32) {
        self.clip_names.insert(name.to_string(), self.clips.len());
        self.clips.push(Clip { row: row as f32, frames: frames as f32, fps, loops, hit, stride });
    }

    /// Say how everything with this actor looks: `models`, `clips` by act, `carrying` by load, `postures`, `death`, `parts`,
    /// `act_parts`, `load_parts`, `choices`, `scale`, `spread`, `free_turn`.
    #[func]
    fn add_look(&mut self, actor: GString, options: VarDictionary) {
        let models = names(options.get("models")).iter().filter_map(|n| self.model_names.get(n).copied()).collect();
        let table = |value: Option<Variant>| value.and_then(|v| v.try_to::<VarDictionary>().ok()).unwrap_or_default();
        let (clips, carrying, postures) = (table(options.get("clips")), table(options.get("carrying")), table(options.get("postures")));
        let find = |value: Option<Variant>| names(value).iter().filter_map(|n| self.clip_names.get(n).copied()).collect::<Vec<_>>();
        let (act_parts, load_parts) = (table(options.get("act_parts")), table(options.get("load_parts")));
        let look = Look {
            models,
            clips: ACTS.iter().map(|act| find(clips.get(*act))).collect(),
            carrying: LOADS.iter().map(|load| find(carrying.get(*load))).collect(),
            gaits: find(options.get("gaits")),
            postures: postures.iter_shared().map(|(k, v)| (k.to_string(), ["", "_walk"].map(|end| self.clip_names.get(&format!("{v}{end}")).copied()))).collect(),
            death: find(options.get("death")),
            parts: bits(options.get("parts")),
            act_parts: ACTS.iter().map(|act| bits(act_parts.get(*act))).collect(),
            load_parts: LOADS.iter().map(|load| bits(load_parts.get(*load))).collect(),
            choices: options.get("choices").and_then(|v| v.try_to::<VarArray>().ok()).map(|a| a.iter_shared().filter_map(|c| c.try_to::<VarArray>().ok()).map(|c| c.iter_shared().map(|v| bits(Some(v))).collect()).collect()).unwrap_or_default(),
            scale: number(&options, "scale", 1.0),
            scale_spread: number(&options, "spread", 0.0),
            animated: options.contains_key("clips"),
            turns_freely: options.get("free_turn").is_some_and(|v| v.booleanize()),
            dust: number(&options, "dust", 0.0),
        };
        self.look_names.insert(actor.to_string(), self.looks.len());
        self.looks.push(look);
        self.sort_looks.clear();
    }

    #[func]
    fn has_look(&self, actor: GString) -> bool {
        self.look_names.contains_key(&actor.to_string())
    }

    /// Actors that have been needed since the last question and have no look yet.
    #[func]
    fn take_missing(&mut self) -> Array<VarDictionary> {
        std::mem::take(&mut self.missing).into_iter().map(|(actor, sort)| {
            let mut entry = vdict! { "actor" => &GString::from(&actor) };
            if let Some((half, height, moves, kind)) = sort {
                entry.set("half", half);
                entry.set("height", height);
                entry.set("moves", moves);
                entry.set("kind", &GString::from(&kind));
            }
            entry
        }).collect()
    }

    /// All actors in the picture of the current turn.
    #[func]
    fn actors(&self) -> PackedStringArray {
        self.frame.sorts.iter().map(|s| GString::from(&s.actor)).collect()
    }

    /// Everything on the map that nobody can touch. Its number on the map decides how it looks.
    #[func]
    fn add_ornament(&mut self, actor: GString, place: Vector3, turn: f32, number: i64) {
        let Some(&look) = self.look_names.get(&actor.to_string()) else { return };
        self.ornaments.push(Ornament { look, place: [place.x, place.y, -place.z], turn, id: number as u32, floats: crate::figures::floats(&actor.to_string()) });
    }

    /// The water of the match has risen.
    #[func]
    fn set_water(&mut self, height: f32) {
        self.water = height;
    }

    #[func]
    fn set_colours(&mut self, colours: PackedColorArray) {
        // Colours of instances arrive in the shaders as they are, so they have to be linear.
        self.colours = colours.as_slice().iter().map(|c| c.srgb_to_linear()).collect();
    }

    /// Meshes for the rings under the selection (round and square) and for the bars above it.
    #[func]
    fn set_marks(&mut self, round: Gd<MultiMesh>, square: Gd<MultiMesh>, bars: Gd<MultiMesh>) {
        self.rings = vec![Some(round), Some(square)];
        self.bars = Some(bars);
    }

    #[func]
    fn select(&mut self, ids: PackedInt32Array) {
        let now = self.now();
        let old = std::mem::take(&mut self.selected);
        self.selected = ids.as_slice().iter().map(|id| (*id as Id, old.get(&(*id as Id)).copied().unwrap_or(now))).collect();
    }

    #[func]
    fn hover(&mut self, ids: PackedInt32Array) {
        self.hovered = ids.as_slice().iter().map(|id| *id as Id).collect();
    }

    #[func]
    pub fn now(&self) -> f64 {
        self.frame.time - TURN_SECONDS + self.elapsed
    }

    /// Draw everything that the camera sees. Returns how many objects that were.
    #[func]
    fn draw(&mut self, camera: Gd<Camera3D>) -> i64 {
        let detail = if self.detail > 0.0 { self.detail } else { 1.0 };
        let view = View { eye: camera.get_global_position(), planes: camera.get_frustum().iter_shared().collect(), detail, number: self.drawn_frames + 1 };
        let now = self.now();
        self.drawn_frames += 1;
        self.spots.clear();
        self.effects.loud = 0.0;
        self.draw_objects(&view, now);
        if !self.bare {
            self.draw_ornaments(&view, now);
        }
        self.draw_corpses(&view, now);
        self.draw_ruins(&view, now);
        self.draw_felled(&view, now);
        self.draw_flights(&view, now);
        self.finish_effects(&view, now);
        self.draw_wakes(&view, now);
        self.draw_marks(now);
        self.draw_hidden(&view);
        for model in &mut self.models {
            model.layers.iter_mut().chain(&mut model.shadow).chain(&mut model.behind).for_each(Layer::upload);
        }
        self.spots.len() as i64
    }

    /// Blows and steps near the ear since the last question, the nearest first.
    #[func]
    fn take_strokes(&mut self) -> VarDictionary {
        let strokes = std::mem::take(&mut self.strokes);
        vdict! {
            "sorts" => &strokes.iter().map(|s| i32::from(s.sort)).collect::<PackedInt32Array>(),
            "acts" => &strokes.iter().map(|s| GString::from(if s.ore { "ore" } else { ACTS[s.act as usize] })).collect::<PackedStringArray>(),
            "ids" => &strokes.iter().map(|s| s.id as i32).collect::<PackedInt32Array>(),
            "places" => &strokes.iter().map(|s| s.place).collect::<PackedVector3Array>(),
        }
    }

    /// What objects of a sort sound like.
    #[func]
    fn sounds(&self, sort: i64) -> VarDictionary {
        let Some(sort) = self.frame.sorts.get(sort as usize) else { return VarDictionary::new() };
        let mut all = VarDictionary::new();
        for (occasion, sound) in &sort.sounds {
            all.set(&GString::from(occasion), &GString::from(sound));
        }
        vdict! { "kind" => &GString::from(&sort.kind), "civ" => &GString::from(&sort.civ), "female" => sort.female, "sounds" => &all }
    }

    /// Number of the sort of something visible, or -1.
    #[func]
    fn sort_number(&self, id: i64) -> i64 {
        self.sort_of(id as Id).map_or(-1, |(shown, _)| i64::from(shown.sort))
    }

    #[func]
    fn battle(&self) -> bool {
        self.frame.battle
    }

    /// How many buildings and how many people are in the picture.
    #[func]
    fn crowd(&self) -> Vector2i {
        let owned = |moves: bool| self.spots.iter().filter(|s| s.owner > 0 && s.moves == moves).count() as i32;
        Vector2i::new(owned(false), owned(true))
    }

    /// How trodden the ground is, every few seconds; first row in the south.
    #[func]
    fn take_wear(&mut self) -> Option<Gd<Image>> {
        if self.frame.number == 0 || self.wear_shown != 0 && self.frame.number < self.wear_shown + 12 {
            return None;
        }
        self.wear_shown = self.frame.number;
        self.wear.image()
    }

    /// The object under a ray from the camera, or 0. Units win over buildings behind them.
    #[func]
    fn object_at(&self, from: Vector3, direction: Vector3) -> i64 {
        let mut best: Option<(f32, Id)> = None;
        for spot in &self.spots {
            // Turn the ray instead of the object.
            let (sin, cos) = (spot.turn + PI).sin_cos();
            let turned = |v: Vector3| Vector3::new(v.x * cos + v.z * sin, v.y, -v.x * sin + v.z * cos);
            let (origin, ray) = (turned(from - spot.place), turned(direction));
            let extra = if spot.moves { 0.6 } else { 0.0 };
            let low = Vector3::new(-spot.half.x - extra, -0.5, -spot.half.y - extra);
            let high = Vector3::new(spot.half.x + extra, spot.height, spot.half.y + extra);
            let (mut near, mut far) = (0.0f32, f32::INFINITY);
            for axis in [Vector3Axis::X, Vector3Axis::Y, Vector3Axis::Z] {
                let (a, b) = ((low[axis] - origin[axis]) / ray[axis], (high[axis] - origin[axis]) / ray[axis]);
                near = near.max(a.min(b));
                far = far.min(a.max(b));
            }
            if near <= far {
                // A soldier in front of a house should not be hard to hit.
                let score = near - if spot.moves { 6.0 } else { 0.0 };
                if best.is_none_or(|(s, _)| score < s) {
                    best = Some((score, spot.id));
                }
            }
        }
        best.map_or(0, |b| i64::from(b.1))
    }

    /// How many objects the picture knows.
    #[func]
    fn frame_size(&self) -> i64 {
        self.frame().shown.len() as i64
    }

    /// Edges of the boxes in which the mouse finds the objects, as pairs of places.
    #[func]
    fn boxes(&self) -> PackedVector3Array {
        let mut lines = PackedVector3Array::new();
        for spot in &self.spots {
            let (sin, cos) = (spot.turn + PI).sin_cos();
            let corner = |x: f32, y: f32, z: f32| spot.place + Vector3::new(x * spot.half.x * cos - z * spot.half.y * sin, y * spot.height, x * spot.half.x * sin + z * spot.half.y * cos);
            for (a, b) in [((-1.0, -1.0), (1.0, -1.0)), ((1.0, -1.0), (1.0, 1.0)), ((1.0, 1.0), (-1.0, 1.0)), ((-1.0, 1.0), (-1.0, -1.0))] {
                for (from, to) in [(corner(a.0, 0.0, a.1), corner(b.0, 0.0, b.1)), (corner(a.0, 1.0, a.1), corner(b.0, 1.0, b.1)), (corner(a.0, 0.0, a.1), corner(a.0, 1.0, a.1))] {
                    lines.push(from);
                    lines.push(to);
                }
            }
        }
        lines
    }

    /// Everything whose middle lies in a rectangle on the screen.
    #[func]
    fn objects_in(&self, camera: Gd<Camera3D>, area: Rect2) -> PackedInt32Array {
        self.spots.iter().filter(|s| {
            let middle = s.place + Vector3::UP * (s.height * 0.35).min(3.0);
            !camera.is_position_behind(middle) && area.contains_point(camera.unproject_position(middle))
        }).map(|s| s.id as i32).collect()
    }

    /// Everything on the map whose kind contains these letters.
    #[func]
    fn named(&self, letters: GString) -> PackedInt32Array {
        let letters = letters.to_string();
        self.frame.shown.iter().filter(|s| self.frame.sorts[usize::from(s.sort)].kind.contains(&letters)).map(|s| s.id as i32).collect()
    }

    /// Where an object is at this moment.
    #[func]
    fn place_of(&self, id: i64) -> Vector3 {
        if let Some(spot) = self.spots.iter().find(|s| i64::from(s.id) == id) {
            return spot.place;
        }
        self.sort_of(id as Id).map_or(Vector3::ZERO, |(s, _)| Vector3::new(s.to[0], s.to[1], -s.to[2]))
    }

    /// The most important facts about something visible, without asking the simulation.
    #[func]
    fn glance(&self, id: i64) -> VarDictionary {
        let Some((shown, sort)) = self.sort_of(id as Id) else { return VarDictionary::new() };
        vdict! {
            "id" => id,
            "owner" => i64::from(shown.owner),
            "kind" => &GString::from(&sort.kind),
            "actor" => &GString::from(&sort.actor),
            "moves" => sort.moves,
            "health" => shown.health,
            "act" => &GString::from(ACTS[shown.act as usize]),
            "load" => &GString::from(LOADS[usize::from(shown.load)]),
            "flags" => i64::from(shown.flags),
            "fogged" => shown.flags & flags::FOGGED != 0,
            "site" => shown.flags & flags::SITE != 0,
            "progress" => shown.progress,
            "rank" => i64::from(sort.rank),
        }
    }

    /// The nearest dry place that nobody of the player has seen yet, except around the places in `avoid`. Infinite if there is none.
    #[func]
    fn unexplored(&self, from: Vector3, avoid: PackedVector3Array, round_map: bool) -> Vector3 {
        const APART: f32 = 36.0;
        const EDGE: f32 = 18.0;
        let sight = &self.frame.sight;
        let (side, Some(map)) = ((sight.len() as f64).sqrt() as usize, &self.map) else { return Vector3::INF };
        if side == 0 {
            return Vector3::INF;
        }
        let whole = map.size as f32 * 4.0;
        let tile = whole / side as f32;
        let mut best = (f32::INFINITY, Vector3::INF);
        for (i, _) in sight.iter().enumerate().filter(|(_, seen)| **seen == 0) {
            let (x, z) = (((i % side) as f32 + 0.5) * tile, ((i / side) as f32 + 0.5) * tile);
            let inside = if round_map { (x - whole / 2.0).hypot(z - whole / 2.0) < whole / 2.0 - EDGE } else { x.min(z) > EDGE && x.max(z) < whole - EDGE };
            let far = (x - from.x).hypot(z + from.z);
            if !inside || far >= best.0 || avoid.as_slice().iter().any(|a| (x - a.x).hypot(z + a.z) < APART) {
                continue;
            }
            let height = self.height_at(x, z);
            if height > self.water {
                best = (far, Vector3::new(x, height, -z));
            }
        }
        best.1
    }

    /// All visible objects of a kind and player; empty texts and -1 stand for any.
    #[func]
    fn find(&self, kind: GString, owner: i64, only_on_screen: bool) -> PackedInt32Array {
        let kind = kind.to_string();
        let fits = |id: Id| self.sort_of(id).is_some_and(|(shown, sort)| (kind.is_empty() || sort.kind == kind) && (owner < 0 || i64::from(shown.owner) == owner) && shown.flags & flags::FOGGED == 0);
        if only_on_screen { self.spots.iter().map(|s| s.id).filter(|id| fits(*id)).map(|i| i as i32).collect() } else { self.frame.shown.iter().map(|s| s.id).filter(|id| fits(*id)).map(|i| i as i32).collect() }
    }
}
