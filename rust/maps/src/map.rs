//! The map that is being made. All of it can be changed through a shared reference, which scripts pass around freely.
use crate::biome::Biome;
use crate::class::Marks;
use crate::environment::Environment;
use crate::random::Random;
use crate::settings::{Civ, Settings};
use crate::terrain::{Name, Terrain};
use crate::vector::{Number, Vec2, disk_area, round, times, vec2};
use data::node::Node;
use data::templates::Templates;
use std::cell::{Cell, RefCell};
use std::collections::BTreeMap;
use std::f64::consts::PI;
use std::path::Path;
use std::rc::Rc;

/// Tiles along the border of the map where nothing can stand.
const BORDER: f64 = 3.0;
/// Heights in scripts are relative to this height of the finished map.
pub const SEA_LEVEL: f64 = 20.0;
/// The lowest and the highest ground that a map can hold.
pub const MIN_HEIGHT: f64 = -SEA_LEVEL;
pub const MAX_HEIGHT: f64 = 65535.0 / data::map::HEIGHT_STEPS as f64 - SEA_LEVEL;
/// First number of an object; the smaller ones are left for the players.
const FIRST_OBJECT: u32 = 150;

/// Something that stands on the map.
#[derive(Clone, Copy, Debug)]
pub struct Object {
    pub id: u32,
    pub template: Name,
    pub player: usize,
    pub position: Vec2,
    /// Counterclockwise from the x axis.
    pub angle: f64,
}

/// Heights of a square, ordered by x and then y.
#[derive(Clone)]
pub struct Heights {
    pub side: usize,
    pub values: Vec<f32>,
}

impl Heights {
    pub fn at(&self, x: usize, y: usize) -> f64 {
        self.values[x * self.side + y].into()
    }

    /// Smallest and largest height.
    pub fn range(&self) -> (f64, f64) {
        let extreme = |choose: fn(f32, f32) -> f32, start| self.values.iter().copied().fold(start, choose);
        (extreme(f32::min, f32::INFINITY).into(), extreme(f32::max, f32::NEG_INFINITY).into())
    }
}

pub struct RandomMap<'a> {
    pub settings: Settings,
    pub random: Random,
    pub environment: RefCell<Environment>,
    pub(crate) root: &'a Path,
    pub(crate) civs: &'a BTreeMap<String, Civ>,
    pub(crate) classes: RefCell<Vec<Marks>>,
    pub(crate) templates: Templates,
    known_templates: RefCell<BTreeMap<String, Rc<Node>>>,
    side: usize,
    /// Heights belong to the middle of tiles instead of their corners.
    tile_centered: Cell<bool>,
    heights: Vec<Cell<f32>>,
    textures: RefCell<Vec<Name>>,
    tiles: Vec<Cell<u16>>,
    objects: RefCell<Vec<Object>>,
    next_object: Cell<u32>,
    /// What terrains put on their tiles. It disappears when the tile is covered again.
    grown: RefCell<BTreeMap<(u32, u32), Object>>,
    failure: RefCell<Option<String>>,
    report: &'a (dyn Fn(u8, &str) + Sync),
    percent: Cell<u8>,
    step: RefCell<String>,
}

impl<'a> RandomMap<'a> {
    pub(crate) fn new(
        root: &'a Path,
        side: usize,
        seed: u32,
        settings: Settings,
        civs: &'a BTreeMap<String, Civ>,
        report: &'a (dyn Fn(u8, &str) + Sync),
    ) -> Self {
        Self {
            random: Random::new(seed),
            environment: RefCell::default(),
            classes: RefCell::default(),
            templates: Templates::new(root.join("simulation/templates")),
            known_templates: RefCell::default(),
            tile_centered: Cell::new(false),
            heights: vec![Cell::new(0.0); (side + 1) * (side + 1)],
            textures: RefCell::default(),
            tiles: vec![Cell::new(0); side * side],
            objects: RefCell::default(),
            next_object: Cell::new(FIRST_OBJECT),
            grown: RefCell::default(),
            failure: RefCell::default(),
            percent: Cell::new(0),
            step: RefCell::default(),
            settings,
            civs,
            root,
            side,
            report,
        }
    }

    /// Cover the whole map with a terrain at the given height. Every script begins with this.
    pub fn start(&self, height: impl Number, terrain: impl Into<Terrain>) {
        let terrain = terrain.into();
        for x in times(self.side) {
            for y in times(self.side) {
                let texture = match terrain {
                    Terrain::Bare(texture) | Terrain::Grown(texture, _) => texture,
                    Terrain::Mixed(choices) => match self.random.pick(choices) {
                        Terrain::Bare(texture) | Terrain::Grown(texture, _) => texture,
                        Terrain::Mixed(_) => panic!("the first terrain cannot be that complicated"),
                    },
                };
                self.set_texture(vec2(x, y), texture);
            }
        }
        self.heights.iter().for_each(|h| h.set(height.number() as f32));
    }

    /// Like `start`, but heights belong to the middle of tiles, which makes slopes softer.
    pub fn start_tile_centered(&self, height: impl Number, terrain: impl Into<Terrain>) {
        self.tile_centered.set(true);
        self.start(height, terrain);
    }

    /// Tell what is being made.
    pub fn log(&self, text: &str) {
        text.clone_into(&mut self.step.borrow_mut());
        (self.report)(self.percent.get(), text);
    }

    /// Tell how much is done.
    pub fn progress(&self, percent: u8) {
        self.percent.set(percent);
        (self.report)(percent, &self.step.borrow());
    }

    /// The map cannot be made. Only the first reason is kept.
    pub fn fail(&self, reason: String) {
        self.failure.borrow_mut().get_or_insert(reason);
    }

    // Measures

    /// Tiles per side.
    pub(crate) fn side(&self) -> usize {
        self.side
    }

    /// Heights per side.
    pub(crate) fn heights_side(&self) -> usize {
        if self.tile_centered.get() { self.side } else { self.side + 1 }
    }

    pub fn size(&self) -> f64 {
        self.side as f64
    }

    pub fn center(&self) -> Vec2 {
        vec2(self.size() / 2.0, self.size() / 2.0)
    }

    pub fn is_circular(&self) -> bool {
        self.settings.circular_map
    }

    fn area_of(&self, size: f64) -> f64 {
        if self.is_circular() { disk_area(size / 2.0) } else { size * size }
    }

    /// A share of the side of the map in tiles.
    pub fn tiles(&self, share: impl Number) -> f64 {
        self.size() * share.number()
    }

    /// The share of the side of the map that the tiles are.
    pub fn share(&self, tiles: impl Number) -> f64 {
        tiles.number() / self.size()
    }

    /// From `min` on tiny maps to `max` on giant ones.
    pub fn scale(&self, min: impl Number, max: impl Number) -> f64 {
        self.scale_between(min, max, 128, 512)
    }

    /// From `min` on maps with `min_size` tiles per side to `max` on those with `max_size`.
    pub fn scale_between(&self, min: impl Number, max: impl Number, min_size: impl Number, max_size: impl Number) -> f64 {
        let (min, min_size) = (min.number(), min_size.number());
        min + (max.number() - min) * (self.size() - min_size) / (max_size.number() - min_size)
    }

    /// Grows with the area of the map from the given amount on tiny maps.
    pub fn scale_area(&self, amount: impl Number) -> f64 {
        amount.number() * self.area_of(self.size()) / self.area_of(128.0)
    }

    // Places

    /// Whether the place is at least the given distance inside of the map.
    pub fn is_inside(&self, at: Vec2, distance: impl Number) -> bool {
        let distance = distance.number();
        if self.is_circular() {
            return round(at.distance_to(self.center())) < self.size() / 2.0 - distance - 1.0;
        }
        at.x >= distance && at.y >= distance && at.x < self.size() - distance && at.y < self.size() - distance
    }

    /// Whether something can stand there.
    pub fn is_passable(&self, at: Vec2) -> bool {
        self.is_inside(at, BORDER)
    }

    /// Whether the place is one of the tiles, however far outside of a round map.
    pub fn is_tile(&self, at: Vec2) -> bool {
        at.x >= 0.0 && at.y >= 0.0 && at.x < self.size() && at.y < self.size()
    }

    /// Whether the place has a height.
    pub fn has_height(&self, at: Vec2) -> bool {
        let side = self.heights_side() as f64;
        at.x >= 0.0 && at.y >= 0.0 && at.x < side && at.y < side
    }

    /// Any tile, for things that need to stand away from the border or for anything else.
    pub fn random_place(&self, passable: bool) -> Vec2 {
        let border = if passable { BORDER } else { 0.0 };
        if self.is_circular() {
            let distance = (self.size() / 2.0 - border) * self.random.float(0, 1).sqrt();
            return self.center() + vec2(distance, 0).rotate(self.random.angle()).floor();
        }
        let coordinate = || self.random.below(border, self.size() - border);
        vec2(coordinate(), coordinate())
    }

    /// The up to eight tiles around a tile.
    pub(crate) fn neighbours(&self, at: Vec2) -> impl Iterator<Item = Vec2> {
        const AROUND: [(i32, i32); 8] = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)];
        AROUND
            .into_iter()
            .map(move |(x, y)| (at + vec2(x, y)).round())
            .filter(|n| self.is_tile(*n))
    }

    // Heights

    fn height_index(&self, at: Vec2) -> usize {
        assert!(self.has_height(at), "{at:?} has no height");
        at.x as usize * self.heights_side() + at.y as usize
    }

    pub fn height(&self, at: Vec2) -> f64 {
        self.heights[self.height_index(at)].get().into()
    }

    pub fn set_height(&self, at: Vec2, height: f64) {
        self.heights[self.height_index(at)].set(height as f32);
    }

    /// Average difference in height to the tiles around.
    pub fn slope(&self, at: Vec2) -> f64 {
        let own = self.height(at);
        let (sum, count) = self
            .neighbours(at)
            .fold((0.0, 0.0), |(sum, count), n| (sum + (self.height(n) - own).abs(), count + 1.0));
        sum / count
    }

    /// A copy of all heights.
    pub fn heights(&self) -> Heights {
        let side = self.heights_side();
        Heights {
            side,
            values: self.heights[..side * side].iter().map(Cell::get).collect(),
        }
    }

    pub fn set_heights(&self, heights: &Heights) {
        assert_eq!(heights.side, self.heights_side());
        self.heights.iter().zip(&heights.values).for_each(|(h, value)| h.set(*value));
    }

    /// Height of the corner of a tile in the finished map.
    fn corner_height(&self, at: Vec2) -> f64 {
        if !self.tile_centered.get() {
            return self.height(at);
        }
        let tiles = [(0, 0), (0, 1), (1, 0), (1, 1)]
            .map(|(x, y)| at - vec2(x, y))
            .into_iter()
            .filter(|t| self.has_height(*t));
        let (sum, count) = tiles.fold((0.0, 0.0), |(sum, count), t| (sum + self.height(t), count + 1.0));
        sum / count
    }

    // Textures and objects

    fn tile_index(&self, at: Vec2) -> usize {
        assert!(self.is_tile(at), "{at:?} is not on the map");
        at.x as usize * self.side + at.y as usize
    }

    pub fn texture(&self, at: Vec2) -> Name {
        self.textures.borrow()[usize::from(self.tiles[self.tile_index(at)].get())]
    }

    pub fn set_texture(&self, at: Vec2, texture: Name) {
        let mut textures = self.textures.borrow_mut();
        let number = textures
            .iter()
            .position(|t| std::ptr::eq(*t, texture))
            .or_else(|| textures.iter().position(|t| *t == texture));
        let number = number.unwrap_or_else(|| {
            textures.push(texture);
            textures.len() - 1
        });
        self.tiles[self.tile_index(at)].set(number as u16);
    }

    pub fn cover(&self, at: Vec2, terrain: Terrain) {
        match terrain {
            Terrain::Bare(texture) => self.set_texture(at, texture),
            Terrain::Grown(texture, template) => {
                if self.is_passable(at) {
                    let object = self.new_object(template, 0, at + vec2(0.5, 0.5), self.random.angle());
                    self.grown.borrow_mut().insert((at.x as u32, at.y as u32), object);
                }
                self.set_texture(at, texture);
            }
            Terrain::Mixed(choices) => self.cover(at, *self.random.pick(choices)),
        }
    }

    /// Take away what a terrain has put on the tile.
    pub fn clear_grown(&self, at: Vec2) {
        self.grown.borrow_mut().remove(&(at.x as u32, at.y as u32));
    }

    fn new_object(&self, template: Name, player: usize, position: Vec2, angle: f64) -> Object {
        let id = self.next_object.replace(self.next_object.get() + 1);
        Object {
            id,
            template,
            player,
            position,
            angle,
        }
    }

    /// Place an object even if it cannot be reached at the border of the map.
    pub fn place_anywhere(&self, template: Name, player: usize, position: Vec2, angle: f64) -> Object {
        let object = self.new_object(template, player, position, angle);
        self.objects.borrow_mut().push(object);
        object
    }

    /// Place an object unless that is too close to the border of the map.
    pub fn place(&self, template: Name, player: usize, position: Vec2, angle: f64) -> Option<Object> {
        self.is_passable(position)
            .then(|| self.place_anywhere(template, player, position, angle))
    }

    pub fn template(&self, name: &str) -> Rc<Node> {
        if let Some(known) = self.known_templates.borrow().get(name) {
            return known.clone();
        }
        let template = self.templates.load(name, &mut Vec::new()).unwrap_or_else(|e| {
            self.fail(e.to_string());
            Node::default()
        });
        self.known_templates
            .borrow_mut()
            .entry(name.to_owned())
            .or_insert(Rc::new(template))
            .clone()
    }

    /// All templates whose names start with the given text.
    pub fn find_templates(&self, start: &str) -> Vec<Name> {
        let names = self.templates.names().unwrap_or_else(|e| {
            self.fail(e.to_string());
            Vec::new()
        });
        names
            .into_iter()
            .filter(|name| name.starts_with(start))
            .map(|name| &*name.leak())
            .collect()
    }

    /// A number of a template such as `Cost/Resources/wood`, zero if there is none.
    pub(crate) fn template_number(&self, template: &str, path: &str) -> f64 {
        self.template(template)
            .get(path)
            .map_or(0.0, |n| n.text.trim().parse().unwrap_or(0.0))
    }

    /// Depth and width of an object in tiles with a margin on every side.
    pub fn object_size(&self, template: &str, margin: impl Number) -> Vec2 {
        let template = self.template(template);
        let number = |node: &Node, path: &str| node.text_at(path).and_then(|t| t.trim().parse().ok()).unwrap_or(0.0);
        let size = if let Some(shape) = template.get("Obstruction/Static") {
            vec2(number(shape, "@depth"), number(shape, "@width"))
        } else if let Some(shapes) = template.get("Obstruction/Obstructions") {
            // Gates have several parts next to each other.
            shapes.children.values().fold(vec2(0, 0), |size, s| {
                vec2(size.x.max(number(s, "@depth")), size.y + number(s, "@width"))
            })
        } else {
            vec2(0, 0)
        };
        size / f64::from(data::map::TILE) + vec2(2, 2) * margin.number()
    }

    /// The biome that was chosen for the match.
    pub fn biome(&self) -> Biome {
        self.biome_named(self.settings.biome)
    }

    pub fn biome_named(&self, id: &str) -> Biome {
        Biome::load(self, id)
    }

    /// The finished map, unless something went wrong.
    pub(crate) fn finish(self, settings: &str) -> Result<data::map::Map, String> {
        if let Some(reason) = self.failure.take() {
            return Err(reason);
        }
        let side = self.side + 1;
        let heights = (0..side * side).map(|i| {
            let height = self.corner_height(vec2(i % side, i / side));
            ((height + SEA_LEVEL) * f64::from(data::map::HEIGHT_STEPS)).floor() as u16
        });
        let heights = heights.collect();
        let tiles: Vec<u16> = (0..self.side * self.side)
            .map(|i| self.tiles[i % self.side * self.side + i / self.side].get())
            .collect();
        // Trees and the like turn the other way around, which nobody can see.
        let objects = self
            .objects
            .borrow()
            .iter()
            .map(|o| (o, PI / 2.0 - o.angle))
            .chain(self.grown.borrow().values().map(|o| (o, o.angle)))
            .map(finished)
            .collect();
        Ok(data::map::Map {
            size: self.side,
            heights,
            textures: self.textures.borrow().iter().map(|t| (*t).to_owned()).collect(),
            priorities: tiles.iter().map(|t| u32::from(*t)).collect(),
            tiles,
            environment: self.environment.borrow().finished(),
            camera: crate::environment::camera(),
            settings: settings.to_owned(),
            objects,
            flights: Vec::new(),
        })
    }
}

fn finished((object, angle): (&Object, f64)) -> data::map::Object {
    let fixed = |value: f64| round(value * 65536.0) as i32;
    let turns = angle / (2.0 * PI);
    data::map::Object {
        id: object.id,
        template: object.template.to_owned(),
        player: object.player as u8,
        x: fixed(object.position.x * f64::from(data::map::TILE)),
        z: fixed(object.position.y * f64::from(data::map::TILE)),
        angle: fixed((turns - round(turns)) * 2.0 * PI),
        garrison: Vec::new(),
        groups: [0; 2],
    }
}
