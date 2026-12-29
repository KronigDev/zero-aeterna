//! The map editor's side of a map: changes it, remembers every step and shows it without a match.
mod terrain;

use crate::painter::{Act, Frame, LOADS, Shown, Sort, TURN_SECONDS, flags};
use crate::preparation::Preparation;
use crate::stage::{Stage, look_of};
use data::map::{Flight, HEIGHT_STEPS, Map, Object, TILE};
use data::node::Node;
use godot::classes::{Image, image};
use godot::prelude::*;
use rayon::prelude::*;
use sim::fixed::Fixed;
use sim::ground::{Ground, Use};
use sim::kind::{Lean, Passability, Shape as Footprint};
use sim::kinds::Kinds;
use sim::setup;
use std::collections::{HashMap, HashSet};
use std::f32::consts::{PI, TAU};
use std::path::{Path, PathBuf};
use std::sync::Arc;
use terrain::{Area, Brush, Shape};

/// So many steps can be taken back.
const MOST_STEPS: usize = 200;

/// Everything about a map at one moment. Parts that did not change are shared with the step before.
#[derive(Clone)]
struct Step {
    heights: Arc<Vec<u16>>,
    tiles: Arc<Vec<u16>>,
    priorities: Arc<Vec<u32>>,
    textures: Arc<Vec<String>>,
    environment: Arc<Node>,
    settings: Arc<String>,
    objects: Arc<Vec<Object>>,
    flights: Arc<Vec<Flight>>,
}

/// Something that is looked at by itself while the map is out of sight.
struct Exhibit {
    object: Object,
    act: Act,
    load: u8,
    dies: bool,
    since: f64,
    /// Flat land in place of that of the map.
    land: Arc<Map>,
}

fn keep<T: PartialEq + Clone>(before: Option<&Arc<T>>, now: &T) -> Arc<T> {
    before.filter(|b| ***b == *now).cloned().unwrap_or_else(|| Arc::new(now.clone()))
}

impl Step {
    fn of(map: &Map, before: Option<&Self>) -> Self {
        Self {
            heights: keep(before.map(|b| &b.heights), &map.heights),
            tiles: keep(before.map(|b| &b.tiles), &map.tiles),
            priorities: keep(before.map(|b| &b.priorities), &map.priorities),
            textures: keep(before.map(|b| &b.textures), &map.textures),
            environment: keep(before.map(|b| &b.environment), &map.environment),
            settings: keep(before.map(|b| &b.settings), &map.settings),
            objects: keep(before.map(|b| &b.objects), &map.objects),
            flights: keep(before.map(|b| &b.flights), &map.flights),
        }
    }

    fn put_back(&self, map: &mut Map) {
        map.size = (self.heights.len() as f64).sqrt().round() as usize - 1;
        map.heights = (*self.heights).clone();
        map.tiles = (*self.tiles).clone();
        map.priorities = (*self.priorities).clone();
        map.textures = (*self.textures).clone();
        map.environment = (*self.environment).clone();
        map.settings = (*self.settings).clone();
        map.objects = (*self.objects).clone();
        map.flights = (*self.flights).clone();
    }

    fn is_same(&self, other: &Self) -> bool {
        self.differences(other).is_empty()
    }

    /// What has to be shown anew when one step replaces the other.
    fn differences(&self, other: &Self) -> Vec<&'static str> {
        let mut found = Vec::new();
        if self.heights.len() != other.heights.len() {
            found.push("size");
        }
        if !Arc::ptr_eq(&self.heights, &other.heights) {
            found.push("heights");
        }
        if !(Arc::ptr_eq(&self.tiles, &other.tiles) && Arc::ptr_eq(&self.priorities, &other.priorities) && Arc::ptr_eq(&self.textures, &other.textures)) {
            found.push("tiles");
        }
        if !Arc::ptr_eq(&self.environment, &other.environment) {
            found.push("environment");
        }
        if !Arc::ptr_eq(&self.settings, &other.settings) || !Arc::ptr_eq(&self.flights, &other.flights) {
            found.push("settings");
        }
        if !Arc::ptr_eq(&self.objects, &other.objects) {
            found.push("objects");
        }
        found
    }
}

#[derive(GodotClass)]
#[class(init, base = RefCounted)]
pub struct Workshop {
    root: PathBuf,
    map: Option<Arc<Map>>,
    kinds: Option<Kinds>,
    peoples: HashMap<String, std::collections::BTreeMap<String, String>>,
    /// People of every player, for stand-ins that become something else for each.
    civs: Vec<String>,
    steps: Vec<Step>,
    at: usize,
    /// Step that lies on the disk.
    saved: Option<usize>,
    /// Parts of height steps that slow brushes have collected.
    rest: Vec<f32>,
    /// Ground that was changed and is not shown yet.
    changed: Option<Area>,
    strokes: u32,
    /// What hangs on the mouse and is not on the map yet.
    ghost: Option<Object>,
    exhibit: Option<Exhibit>,
    sorts: Arc<Vec<Sort>>,
    /// Sorts by template, people and body; nothing for what cannot be shown.
    numbers: HashMap<(String, u8, usize), Option<u16>>,
    /// Radius and height of things that only decorate the map.
    extents: HashMap<String, Vector2>,
    shown: u64,
    clock: f64,
    base: Base<RefCounted>,
}

fn unit(value: i32) -> f32 {
    value as f32 / 65536.0
}

fn fixed(value: f32) -> i32 {
    (f64::from(value) * 65536.0).round() as i32
}

/// Name of the actor of something that only decorates the map.
fn actor_of(template: &str) -> Option<&str> {
    template.strip_prefix("actor|").map(|a| a.trim_end_matches(".xml"))
}

impl Workshop {
    fn map_mut(&mut self) -> &mut Map {
        Arc::make_mut(self.map.as_mut().expect("a map has to be open"))
    }

    fn ready(&self) -> &Arc<Map> {
        self.map.as_ref().expect("a map has to be open")
    }

    pub fn shared(&self) -> Option<Arc<Map>> {
        self.map.clone()
    }

    fn open_map(&mut self, map: Map) {
        self.steps = vec![Step::of(&map, None)];
        self.at = 0;
        self.saved = Some(0);
        self.map = Some(Arc::new(map));
        self.ghost = None;
        self.exhibit = None;
        self.rest.clear();
        self.changed = None;
        self.learn_civs();
    }

    fn learn_civs(&mut self) {
        let settings = setup::Settings::read(&self.ready().settings).unwrap_or_default();
        let civs: Vec<String> = settings.player_data.iter().map(|p| p.as_ref().and_then(|p| p.civ.clone()).filter(|c| self.peoples.contains_key(c)).unwrap_or_else(|| "athen".to_owned())).collect();
        if civs != self.civs {
            self.civs = civs;
            self.numbers.retain(|(name, _, _), _| !name.contains("skirmish/"));
        }
    }

    fn mark(&mut self, area: Option<Area>) -> bool {
        if let Some(area) = area {
            self.changed = Some(self.changed.map_or(area, |c| c.join(area)));
        }
        area.is_some()
    }

    fn sort(&mut self, template: &str, player: u8, id: u32) -> Option<u16> {
        // Up to six different people of one kind.
        let key = (template.to_owned(), if template.contains("skirmish/") { player } else { 0 }, id as usize % 6);
        if let Some(number) = self.numbers.get(&key) {
            return *number;
        }
        let sort = if let Some(actor) = actor_of(template) {
            let extent = self.extents.get(actor).copied().unwrap_or(Vector2::new(1.0, 2.0));
            let radius = Fixed(fixed(extent.x.clamp(0.5, 40.0)));
            Some(Sort { kind: template.to_owned(), actor: actor.to_owned(), minimap: String::new(), minimap_sign: String::new(), sounds: Vec::new(), civ: String::new(), female: false, footprint: Footprint::Circle(radius), height: extent.y, bar_width: 0.0, bar_height: 0.0, lean: Lean::Upright, moves: false, wall: false, solid: true, rank: 0, supply: None, has_rank: false, has_health: false, auras: Vec::new() })
        } else {
            self.kind_of(template, player).map(|kind| Sort { solid: true, ..Sort::new(&kind, id) })
        };
        let number = sort.filter(|s| !s.actor.is_empty()).map(|sort| {
            Arc::make_mut(&mut self.sorts).push(sort);
            (self.sorts.len() - 1) as u16
        });
        self.numbers.insert(key, number);
        number
    }

    fn kind_of(&mut self, template: &str, player: u8) -> Option<Arc<sim::kind::Kind>> {
        let kinds = self.kinds.as_mut()?;
        let civ = self.civs.get(usize::from(player)).map_or("athen", |c| if c == "gaia" { "athen" } else { c.as_str() });
        let none = std::collections::BTreeMap::new();
        let name = kinds.replacement(template, civ, self.peoples.get(civ).unwrap_or(&none)).unwrap_or_else(|| template.to_owned());
        kinds.get(&name).or_else(|_| kinds.get(template)).ok()
    }

    /// The one thing that is looked at, on flat land in the middle of the map.
    // Both pictures are marked as a jump: trees that are missing in the next one have not been felled.
    fn picture_alone(&mut self, exhibit: &Exhibit) -> Frame {
        const PACE: f32 = 9.0;
        let time = self.clock + TURN_SECONDS;
        let object = &exhibit.object;
        let mut shown = Vec::new();
        if let Some(sort) = self.sort(&object.template, object.player, object.id) {
            let (mut y, mut walk, mut run) = (0.0, PACE, PACE * 1.7);
            if actor_of(&object.template).is_none() && let Some(kind) = self.kind_of(&object.template, object.player) {
                y += kind.look.altitude.to_f32();
                if let Some(motion) = &kind.motion {
                    walk = motion.walk_speed.to_f32();
                    run = walk * motion.run_multiplier.to_f32().max(1.1);
                }
            }
            let speed = match exhibit.act {
                Act::Walk => walk,
                Act::Run => run,
                _ => 0.0,
            };
            let (place, turn) = ([unit(object.x), y, unit(object.z)], unit(object.angle));
            shown.push(Shown { id: object.id, looks: object.id, sort, owner: object.player, act: exhibit.act, flags: if exhibit.dies { flags::CARCASS } else { 0 }, load: exhibit.load, posture: 0, from: place, to: place, turn_from: turn, turn_to: turn, since: exhibit.since, beat: 0.0, interval: 0.0, speed, health: 1.0, progress: 1.0, fill: 1.0 });
        }
        self.shown += 1;
        Frame { number: self.shown, time, shown, sorts: self.sorts.clone(), jumped: true, ..Frame::default() }
    }

    fn picture(&mut self) -> Frame {
        let map = self.ready().clone();
        let inside: HashSet<u32> = map.objects.iter().flat_map(|o| &o.garrison).copied().collect();
        let water = map.environment.get("Water/WaterBody/Height").map_or(0.0, |n| unit(n.number()));
        let time = self.clock + TURN_SECONDS;
        let mut shown = Vec::with_capacity(map.objects.len());
        let ghost = self.ghost.clone();
        for object in map.objects.iter().chain(&ghost).filter(|o| !inside.contains(&o.id)) {
            let Some(sort) = self.sort(&object.template, object.player, object.id) else { continue };
            let (x, z) = (unit(object.x), unit(object.z));
            let mut y = map.height_at(x, z);
            if let Some(actor) = actor_of(&object.template) {
                if crate::figures::floats(actor) {
                    y = y.max(water);
                }
            } else if let Some(kind) = self.kind_of(&object.template, object.player) {
                if kind.look.floats {
                    y = y.max(water) - kind.look.float_depth.to_f32();
                }
                y += kind.look.altitude.to_f32();
            }
            let turn = unit(object.angle);
            shown.push(Shown { id: object.id, looks: object.id, sort, owner: object.player, act: Act::Idle, flags: 0, load: 0, posture: 0, from: [x, y, z], to: [x, y, z], turn_from: turn, turn_to: turn, since: 0.0, beat: 0.0, interval: 0.0, speed: 0.0, health: 1.0, progress: 1.0, fill: 1.0 });
        }
        // The one at the mouse has the number that it will get, but not the last place.
        shown.sort_by_key(|s| s.id);
        self.shown += 1;
        Frame { number: self.shown, time, shown, sorts: self.sorts.clone(), jumped: true, ..Frame::default() }
    }

    fn chosen(&self, ids: &PackedInt32Array) -> HashSet<u32> {
        ids.as_slice().iter().map(|i| *i as u32).collect()
    }

    fn change_objects(&mut self, ids: &PackedInt32Array, change: impl Fn(&mut Object)) {
        let ids = self.chosen(ids);
        self.map_mut().objects.iter_mut().filter(|o| ids.contains(&o.id)).for_each(change);
    }

    fn free_number(&self) -> u32 {
        self.ready().objects.iter().map(|o| o.id).max().unwrap_or(10) + 1
    }

    /// Keep a place inside the map.
    fn inside(&self, x: f32, z: f32) -> (i32, i32) {
        let end = (self.ready().size as i32 * TILE) as f32 - 0.01;
        (fixed(x.clamp(0.0, end)), fixed(z.clamp(0.0, end)))
    }

    fn go_to(&mut self, step: usize) -> PackedStringArray {
        let different = self.steps[self.at].differences(&self.steps[step]);
        self.at = step;
        let step = self.steps[step].clone();
        step.put_back(self.map_mut());
        self.rest.clear();
        self.learn_civs();
        different.iter().map(|d| GString::from(*d)).collect()
    }
}

/// Every angle between 0 and a full turn.
fn turned(angle: i32, by: f32) -> i32 {
    fixed((unit(angle) + by).rem_euclid(TAU))
}

#[godot_api]
impl Workshop {
    /// Read what there is to put on maps. Returns what went wrong.
    #[func]
    fn load(&mut self, data: GString) -> GString {
        self.root = PathBuf::from(data.to_string());
        let root = self.root.join("simulation");
        let result = (|| -> Result<(), String> {
            self.kinds = Some(Kinds::new(&root)?);
            self.peoples = setup::stand_ins(&root)?.into_iter().collect();
            Ok(())
        })();
        GString::from(&result.err().unwrap_or_default())
    }

    // Files

    /// An empty map of one kind of ground.
    #[func]
    fn blank(&mut self, size: i64, texture: GString, height: f32, settings: GString) {
        let size = size.clamp(16, 1024) as usize;
        let mut environment = Node::default();
        environment.make("Water/WaterBody/Height").text = "20".to_owned();
        self.open_map(Map {
            size,
            heights: vec![(height.clamp(0.0, 700.0) * HEIGHT_STEPS as f32) as u16; (size + 1) * (size + 1)],
            textures: vec![texture.to_string()],
            tiles: vec![0; size * size],
            priorities: vec![0; size * size],
            environment,
            camera: Node::default(),
            settings: settings.to_string(),
            objects: Vec::new(),
            flights: Vec::new(),
        });
        self.saved = None;
    }

    /// Open a map by its path without ending. Returns what went wrong.
    #[func]
    fn open(&mut self, path: GString) -> GString {
        match Map::load(Path::new(&path.to_string())) {
            Ok(map) => {
                self.open_map(map);
                GString::new()
            }
            Err(e) => GString::from(&e.to_string()),
        }
    }

    #[func]
    fn open_bytes(&mut self, bytes: PackedByteArray) -> GString {
        match Map::from_bytes(bytes.as_slice()) {
            Ok(map) => {
                self.open_map(map);
                GString::new()
            }
            Err(e) => GString::from(&e.to_string()),
        }
    }

    /// Go on with a random map that has been prepared.
    #[func]
    fn take(&mut self, preparation: Gd<Preparation>) -> GString {
        let mut preparation = preparation;
        let ready = preparation.bind_mut().take();
        match ready {
            Ok(ready) => {
                self.open_map((*ready.map).clone());
                self.saved = None;
                GString::new()
            }
            Err(problem) => GString::from(&problem),
        }
    }

    #[func]
    fn bytes(&self) -> PackedByteArray {
        PackedByteArray::from(self.ready().to_bytes())
    }

    /// Write the map to `<path>.map`. Returns what went wrong.
    #[func]
    fn save(&mut self, path: GString) -> GString {
        terrain::forget_unused(self.map_mut());
        let written = std::fs::write(format!("{path}.map"), self.ready().to_bytes());
        if written.is_ok() {
            self.commit();
            self.saved = Some(self.at);
        }
        GString::from(&written.err().map(|e| e.to_string()).unwrap_or_default())
    }

    /// Whether there is something that would be lost.
    #[func]
    fn is_changed(&self) -> bool {
        self.saved != Some(self.at)
    }

    /// Treat the map as changed or not, after a test of it.
    #[func]
    fn set_changed(&mut self, changed: bool) {
        self.saved = (!changed).then_some(self.at);
    }

    // Steps

    /// End of a step: from here on it can be taken back. Returns false if nothing has changed.
    #[func]
    fn commit(&mut self) -> bool {
        let step = Step::of(self.ready(), self.steps.get(self.at));
        if self.steps[self.at].is_same(&step) {
            return false;
        }
        self.steps.truncate(self.at + 1);
        if self.saved.is_some_and(|s| s > self.at) {
            self.saved = None;
        }
        self.steps.push(step);
        if self.steps.len() > MOST_STEPS {
            self.steps.remove(0);
            self.saved = self.saved.and_then(|s| s.checked_sub(1));
        }
        self.at = self.steps.len() - 1;
        self.learn_civs();
        true
    }

    /// Take back what has happened since the last step.
    #[func]
    fn discard(&mut self) -> PackedStringArray {
        let now = Step::of(self.ready(), self.steps.get(self.at));
        let different = self.steps[self.at].differences(&now);
        let at = self.at;
        self.go_to(at);
        different.iter().map(|d| GString::from(*d)).collect()
    }

    #[func]
    fn can_undo(&self) -> bool {
        self.at > 0
    }

    #[func]
    fn can_redo(&self) -> bool {
        self.at + 1 < self.steps.len()
    }

    /// Returns what has to be shown anew: size, heights, tiles, environment, settings, objects.
    #[func]
    fn undo(&mut self) -> PackedStringArray {
        if self.can_undo() { self.go_to(self.at - 1) } else { PackedStringArray::new() }
    }

    #[func]
    fn redo(&mut self) -> PackedStringArray {
        if self.can_redo() { self.go_to(self.at + 1) } else { PackedStringArray::new() }
    }

    // Settings

    #[func]
    fn settings(&self) -> GString {
        GString::from(&self.ready().settings)
    }

    /// All ways for the camera, as in `WorldMap.flights`.
    #[func]
    fn flights(&self) -> GString {
        GString::from(&serde_json::to_string(&self.ready().flights).unwrap_or_default())
    }

    #[func]
    fn set_flights(&mut self, flights: GString) -> bool {
        let Ok(flights) = serde_json::from_str(&flights.to_string()) else { return false };
        self.map_mut().flights = flights;
        true
    }

    #[func]
    fn set_settings(&mut self, settings: GString) {
        self.map_mut().settings = settings.to_string();
        self.learn_civs();
    }

    #[func]
    fn set_environment(&mut self, path: GString, value: GString) {
        self.map_mut().environment.make(&path.to_string()).text = value.to_string();
    }

    // Ground

    #[func]
    fn size(&self) -> i64 {
        self.ready().size as i64
    }

    #[func]
    fn height_at(&self, x: f32, z: f32) -> f32 {
        self.ready().height_at(x, -z)
    }

    #[func]
    fn texture_at(&self, x: f32, z: f32) -> GString {
        GString::from(terrain::texture_at(self.ready(), x, -z).unwrap_or_default())
    }

    /// Change the heights under a brush: raise, ridge, smooth, roughen or flatten. `amount` is in units, `level` the height to flatten to.
    #[func]
    fn shape(&mut self, tool: GString, place: Vector2, radius: f32, square: bool, amount: f32, level: f32) -> bool {
        let shape = match tool.to_string().as_str() {
            "raise" => Shape::Raise,
            "ridge" => Shape::Ridge,
            "smooth" => Shape::Smooth,
            "roughen" => Shape::Roughen,
            _ => Shape::Flatten,
        };
        self.strokes += 1;
        let (mut rest, salt) = (std::mem::take(&mut self.rest), self.strokes);
        let area = terrain::shape(self.map_mut(), &mut rest, Brush { x: place.x, z: -place.y, radius, square }, shape, amount, level, salt);
        self.rest = rest;
        self.mark(area)
    }

    #[func]
    fn paint(&mut self, place: Vector2, radius: f32, square: bool, texture: GString, above: bool) -> bool {
        let area = terrain::paint(self.map_mut(), Brush { x: place.x, z: -place.y, radius, square }, &texture.to_string(), above);
        self.mark(area)
    }

    #[func]
    fn replace(&mut self, place: Vector2, texture: GString) -> bool {
        let area = terrain::replace(self.map_mut(), place.x, -place.y, &texture.to_string());
        self.mark(area)
    }

    #[func]
    fn fill(&mut self, place: Vector2, texture: GString) -> bool {
        let area = terrain::fill(self.map_mut(), place.x, -place.y, &texture.to_string());
        self.mark(area)
    }

    /// A new size in tiles; the old ground is moved by some tiles to the east and north.
    #[func]
    fn resize(&mut self, size: i64, east: i64, north: i64) {
        terrain::resize(self.map_mut(), size.clamp(16, 1024) as usize, [east as i32, north as i32]);
        self.rest.clear();
    }

    /// Take the heights from the brightness of a picture; white becomes `most` units high.
    #[func]
    fn heights_from(&mut self, picture: Gd<Image>, most: f32) {
        let mut picture = picture;
        if picture.is_compressed() {
            picture.decompress();
        }
        picture.convert(image::Format::RF);
        let values: Vec<f32> = picture.get_data().as_slice().as_chunks::<4>().0.iter().map(|b| f32::from_le_bytes([b[0], b[1], b[2], b[3]])).collect();
        let (width, height) = (picture.get_width() as usize, picture.get_height() as usize);
        if width == 0 || height == 0 {
            return;
        }
        terrain::from_picture(self.map_mut(), &values, width, height, most);
        self.rest.clear();
        self.mark(Some(Area { low: [0, 0], high: [self.ready().size; 2] }));
    }

    /// Tiles and corners that have changed since the last question: west, south, width and depth. Nothing has changed if the size is zero.
    #[func]
    fn take_changed(&mut self) -> Rect2i {
        self.changed.take().map_or(Rect2i::default(), |a| Rect2i::from_components(a.low[0] as i32, a.low[1] as i32, (a.high[0] - a.low[0]) as i32 + 1, (a.high[1] - a.low[1]) as i32 + 1))
    }

    /// Where the ground alone keeps people and ships from going and buildings from standing: a bit per use, first row in the south.
    /// 1 people, 2 large machines, 4 ships, 8 buildings on land, 16 buildings at the shore.
    #[func]
    fn blocked(&self, round: bool) -> Option<Gd<Image>> {
        let map = self.ready();
        let water = Fixed(map.environment.get("Water/WaterBody/Height").map_or(0, Node::number));
        let ground = Ground::new(map.size, map.heights.clone(), water, round);
        let side = ground.side();
        let uses = [Use::Walk(Passability::Default), Use::Walk(Passability::Large), Use::Walk(Passability::Ship), Use::BuildOnLand, Use::BuildOnShore].map(|u| ground.layer(u).natural());
        let bytes: Vec<u8> = (0..side * side).into_par_iter().map(|i| uses.iter().enumerate().fold(0, |all, (bit, layer)| all | u8::from(layer.get(i % side, i / side)) << bit)).collect();
        Image::create_from_data(side, side, false, image::Format::R8, &PackedByteArray::from(bytes))
    }

    /// How far on top the texture of every tile lies, as far as a byte reaches; first row in the south.
    #[func]
    fn priorities(&self) -> Option<Gd<Image>> {
        let map = self.ready();
        let low = map.priorities.iter().min().copied().unwrap_or(0);
        let bytes: Vec<u8> = map.priorities.iter().map(|p| (p - low).min(255) as u8).collect();
        Image::create_from_data(map.size as i32, map.size as i32, false, image::Format::R8, &PackedByteArray::from(bytes))
    }

    // Objects

    /// Names of the folders and templates in a folder of templates; folders end with a slash.
    #[func]
    fn templates(&self, folder: GString) -> PackedStringArray {
        let Some(kinds) = &self.kinds else { return PackedStringArray::new() };
        let folder = folder.to_string();
        kinds.folders(&folder).iter().map(|f| GString::from(&format!("{folder}/{f}/"))).chain(kinds.names(&folder).iter().map(GString::from)).collect()
    }

    /// Actors on the map whose size is not known yet.
    #[func]
    fn strangers(&self) -> PackedStringArray {
        let mut names: Vec<&str> = self.numbers.keys().filter_map(|(name, _, _)| actor_of(name)).filter(|a| !self.extents.contains_key(*a)).collect();
        names.sort_unstable();
        names.dedup();
        names.iter().map(|n| GString::from(*n)).collect()
    }

    /// How large something is that only decorates the map: radius and height.
    #[func]
    fn set_extent(&mut self, actor: GString, extent: Vector2) {
        let actor = actor.to_string();
        self.numbers.retain(|(name, _, _), _| actor_of(name) != Some(&actor));
        self.extents.insert(actor, extent);
    }

    /// How large something is on the map: radius and height.
    #[func]
    fn size_of(&mut self, template: GString, player: i64) -> Vector2 {
        let Some(sort) = self.sort(&template.to_string(), player as u8, 0) else { return Vector2::ZERO };
        let sort = &self.sorts[usize::from(sort)];
        let radius = match sort.footprint {
            Footprint::Circle(radius) => radius.to_f32(),
            Footprint::Square(width, depth) => width.to_f32().hypot(depth.to_f32()) / 2.0,
        };
        Vector2::new(radius, sort.height)
    }

    /// Actors that something may appear as, one after the other: some people are men or women, depending on their number.
    #[func]
    fn bodies(&mut self, template: GString, player: i64) -> PackedStringArray {
        let template = template.to_string();
        if let Some(actor) = actor_of(&template) {
            return PackedStringArray::from([GString::from(actor)]);
        }
        let Some(kind) = self.kind_of(&template, player as u8) else { return PackedStringArray::new() };
        (0..kind.phenotypes.len().max(1) as u32).map(|body| GString::from(&Sort::new(&kind, body).actor)).collect()
    }

    /// Which of so many looks an object with this number has.
    #[func]
    fn look_of(&self, number: i64, looks: i64) -> i64 {
        look_of(number as u32, looks.max(1) as usize) as i64
    }

    /// Free numbers for objects that are to have one body and one look.
    #[func]
    fn numbers_for(&self, count: i64, bodies: i64, body: i64, looks: i64, look: i64) -> PackedInt32Array {
        let used: HashSet<u32> = self.ready().objects.iter().map(|o| o.id).collect();
        let fits = |n: &u32| !used.contains(n) && i64::from(*n) % bodies.max(1) == body && self.look_of(i64::from(*n), looks) == look;
        // The original leaves the first numbers to other things. The end is there for looks that nothing has.
        (10..1_000_000).filter(fits).take(count as usize).map(|n| n as i32).collect()
    }

    /// Give objects other numbers, because these decide how they look.
    #[func]
    fn renumber(&mut self, ids: PackedInt32Array, numbers: PackedInt32Array) {
        let new: HashMap<u32, u32> = ids.as_slice().iter().zip(numbers.as_slice()).map(|(old, new)| (*old as u32, *new as u32)).collect();
        let now = |id: u32| new.get(&id).copied().unwrap_or(id);
        let objects = &mut self.map_mut().objects;
        for object in objects.iter_mut() {
            object.id = now(object.id);
            object.garrison.iter_mut().for_each(|g| *g = now(*g));
            object.groups = object.groups.map(now);
        }
        objects.sort_by_key(|o| o.id);
    }

    /// Put something on the map under a number that is free. Returns it.
    #[func]
    fn place(&mut self, template: GString, player: i64, x: f32, z: f32, angle: f32, number: i64) -> i64 {
        let id = number as u32;
        let (x, z) = self.inside(x, -z);
        let objects = &mut self.map_mut().objects;
        let at = objects.partition_point(|o| o.id < id);
        objects.insert(at, Object { id, template: template.to_string(), player: player as u8, x, z, angle: turned(0, angle), garrison: Vec::new(), groups: [0, 0] });
        i64::from(id)
    }

    /// Show something at the mouse that is not on the map yet, with the number that it would get; an empty name ends that.
    #[func]
    fn hold(&mut self, template: GString, player: i64, x: f32, z: f32, angle: f32, number: i64) {
        let template = template.to_string();
        self.ghost = (!template.is_empty()).then(|| {
            let (x, z) = self.inside(x, -z);
            Object { id: number as u32, template, player: player as u8, x, z, angle: turned(0, angle), garrison: Vec::new(), groups: [0, 0] }
        });
    }

    #[func]
    fn remove(&mut self, ids: PackedInt32Array) {
        let ids = self.chosen(&ids);
        // Whoever is inside goes as well.
        let inside: HashSet<u32> = self.ready().objects.iter().filter(|o| ids.contains(&o.id)).flat_map(|o| o.garrison.clone()).collect();
        let objects = &mut self.map_mut().objects;
        objects.retain(|o| !ids.contains(&o.id) && !inside.contains(&o.id));
        objects.iter_mut().for_each(|o| o.garrison.retain(|g| !ids.contains(g)));
    }

    #[func]
    fn move_by(&mut self, ids: PackedInt32Array, by: Vector2) {
        let end = (self.ready().size as i32 * TILE) as f32 - 0.01;
        let put = |v: i32, by: f32| fixed((unit(v) + by).clamp(0.0, end));
        self.change_objects(&ids, |o| (o.x, o.z) = (put(o.x, by.x), put(o.z, -by.y)));
    }

    /// Turn everything around the middle of all, or everything around itself.
    #[func]
    fn turn_by(&mut self, ids: PackedInt32Array, angle: f32, together: bool) {
        let middle = self.middle_of(&ids);
        let end = (self.ready().size as i32 * TILE) as f32 - 0.01;
        let (sin, cos) = angle.sin_cos();
        self.change_objects(&ids, |o| {
            o.angle = turned(o.angle, angle);
            if together {
                let (dx, dz) = (unit(o.x) - middle.x, unit(o.z) - middle.y);
                o.x = fixed((middle.x + dx * cos + dz * sin).clamp(0.0, end));
                o.z = fixed((middle.y - dx * sin + dz * cos).clamp(0.0, end));
            }
        });
    }

    /// Let something look towards a place.
    #[func]
    fn turn_to(&mut self, ids: PackedInt32Array, x: f32, z: f32) {
        self.change_objects(&ids, |o| o.angle = turned(0, (x - unit(o.x)).atan2(-z - unit(o.z))));
    }

    #[func]
    fn give_to(&mut self, ids: PackedInt32Array, player: i64) {
        self.change_objects(&ids, |o| o.player = player as u8);
    }

    /// Everything about one object: template, player, x, z, angle and how many are inside.
    #[func]
    fn object(&self, id: i64) -> VarDictionary {
        let Some(object) = self.ready().objects.iter().find(|o| i64::from(o.id) == id) else { return VarDictionary::new() };
        vdict! {
            "template" => &GString::from(&object.template),
            "player" => i64::from(object.player),
            "x" => unit(object.x),
            "z" => -unit(object.z),
            "angle" => unit(object.angle),
            "inside" => object.garrison.len() as i64,
        }
    }

    #[func]
    fn change_kind(&mut self, ids: PackedInt32Array, template: GString) {
        let template = template.to_string();
        self.change_objects(&ids, |o| o.template.clone_from(&template));
    }

    /// Let units live in a building from the start.
    #[func]
    fn garrison(&mut self, ids: PackedInt32Array, holder: i64) {
        let guests = self.chosen(&ids);
        for object in &mut self.map_mut().objects {
            object.garrison.retain(|g| !guests.contains(g));
            if i64::from(object.id) == holder {
                object.garrison.extend(guests.iter().filter(|g| i64::from(**g) != holder));
                object.garrison.sort_unstable();
            }
        }
    }

    /// Everybody comes out and stands around the building.
    #[func]
    fn empty(&mut self, holder: i64) {
        let map = self.ready();
        let Some(place) = map.objects.iter().find(|o| i64::from(o.id) == holder).cloned() else { return };
        let count = place.garrison.len() as f32;
        for object in &mut self.map_mut().objects {
            if i64::from(object.id) == holder {
                object.garrison.clear();
            } else if let Some(number) = place.garrison.iter().position(|g| *g == object.id) {
                let (sin, cos) = (number as f32 / count * TAU).sin_cos();
                (object.x, object.z) = (place.x + fixed(sin * 24.0), place.z + fixed(cos * 24.0));
            }
        }
    }

    #[func]
    fn count(&self) -> i64 {
        self.ready().objects.len() as i64
    }

    /// Numbers of everything with this template, or of all.
    #[func]
    fn like(&self, template: GString, player: i64) -> PackedInt32Array {
        let template = template.to_string();
        self.ready().objects.iter().filter(|o| (template.is_empty() || o.template == template) && (player < 0 || i64::from(o.player) == player)).map(|o| o.id as i32).collect()
    }

    fn middle_of(&self, ids: &PackedInt32Array) -> Vector2 {
        let ids = self.chosen(ids);
        let (mut sum, mut count) = ([0.0f64; 2], 0.0);
        for object in self.ready().objects.iter().filter(|o| ids.contains(&o.id)) {
            sum = [sum[0] + f64::from(unit(object.x)), sum[1] + f64::from(unit(object.z))];
            count += 1.0;
        }
        if count == 0.0 { Vector2::ZERO } else { Vector2::new((sum[0] / count) as f32, (sum[1] / count) as f32) }
    }

    /// The chosen objects as text, with places around their middle.
    #[func]
    fn copy(&self, ids: PackedInt32Array) -> GString {
        let middle = self.middle_of(&ids);
        let chosen = self.chosen(&ids);
        let map = self.ready();
        let guests: HashSet<u32> = map.objects.iter().filter(|o| chosen.contains(&o.id)).flat_map(|o| o.garrison.clone()).collect();
        let objects: Vec<Object> = map.objects.iter().filter(|o| chosen.contains(&o.id) || guests.contains(&o.id)).cloned().map(|o| Object { x: o.x - fixed(middle.x), z: o.z - fixed(middle.y), ..o }).collect();
        GString::from(&serde_json::to_string(&objects).unwrap_or_default())
    }

    /// Put copied objects around a place. Returns their new numbers.
    #[func]
    fn paste(&mut self, text: GString, x: f32, z: f32) -> PackedInt32Array {
        let Ok(objects) = serde_json::from_str::<Vec<Object>>(&text.to_string()) else { return PackedInt32Array::new() };
        let first = self.free_number();
        let numbers: HashMap<u32, u32> = objects.iter().enumerate().map(|(i, o)| (o.id, first + i as u32)).collect();
        let mut made = Vec::new();
        for object in objects {
            let (px, pz) = self.inside(x + unit(object.x), -z + unit(object.z));
            made.push(numbers[&object.id] as i32);
            let garrison = object.garrison.iter().filter_map(|g| numbers.get(g).copied()).collect();
            self.map_mut().objects.push(Object { id: numbers[&object.id], x: px, z: pz, garrison, groups: [0, 0], ..object });
        }
        PackedInt32Array::from(made)
    }

    // Display

    /// Show one thing by itself in place of the map: with a number for its look, what it does (or `death`) and what it carries.
    #[func]
    fn show_alone(&mut self, template: GString, player: i64, number: i64, act: GString, load: GString) {
        let map = self.ready().clone();
        let land = self.exhibit.take().map_or_else(|| Arc::new(Map { heights: vec![0; map.heights.len()], environment: Node::default(), objects: Vec::new(), ..(*map).clone() }), |e| e.land);
        let (act, load) = (act.to_string(), load.to_string());
        let middle = fixed((map.size as i32 * TILE) as f32 / 2.0);
        let object = Object { id: number as u32, template: template.to_string(), player: player as u8, x: middle, z: middle, angle: fixed(PI), garrison: Vec::new(), groups: [0, 0] };
        self.exhibit = Some(Exhibit { object, act: Act::named(&act).unwrap_or_default(), load: LOADS.iter().position(|l| *l == load).unwrap_or(0) as u8, dies: act == "death", since: self.clock + TURN_SECONDS, land });
    }

    #[func]
    fn show_map(&mut self) {
        self.exhibit = None;
    }

    /// Show the map on the stage. `clock` are seconds that never stand still.
    #[func]
    fn present(&mut self, stage: Gd<Stage>, clock: f64) {
        let mut stage = stage;
        self.clock = clock;
        let exhibit = self.exhibit.take();
        let (frame, map) = match &exhibit {
            Some(exhibit) => (self.picture_alone(exhibit), exhibit.land.clone()),
            None => (self.picture(), self.ready().clone()),
        };
        self.exhibit = exhibit;
        let mut stage = stage.bind_mut();
        stage.exchange_map(map);
        stage.present(frame);
    }

    #[func]
    fn pass_time(&self, stage: Gd<Stage>, clock: f64) {
        let mut stage = stage;
        stage.bind_mut().set_elapsed(TURN_SECONDS + clock - self.clock);
    }
}
