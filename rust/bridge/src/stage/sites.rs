//! Building sites: stakes with ropes, scaffolds that grow with the walls, stacks of material that get used up, a crane.
use super::{Stage, View, chance, mix};
use godot::prelude::*;
use std::collections::{BTreeSet, HashMap};
use std::f32::consts::{FRAC_PI_2, PI, TAU};

/// Size of one bay of a scaffold, as in tools/world/sites.py.
const WIDE: f32 = 4.6;
const DEEP: f32 = 2.2;
const HIGH: f32 = 3.9;
/// Buildings lower than this are built from the ground.
const LOW: f32 = 5.0;
const STOREYS: i32 = 5;

#[derive(Default)]
pub(super) struct Sites {
    /// The same models with walls that can be cut off.
    growing: HashMap<usize, usize>,
    wanted: BTreeSet<usize>,
    pieces: Option<Pieces>,
}

#[derive(Clone)]
struct Pieces {
    bays: Vec<usize>,
    piles: Vec<usize>,
    stake: usize,
    rope: usize,
    crane: usize,
}

pub(super) struct Site {
    pub id: u32,
    pub place: Vector3,
    pub turn: f32,
    pub half: Vector2,
    pub round: bool,
    pub height: f32,
    pub progress: f32,
    /// How much of the scaffold stands, from 0 to 1.
    pub scaffold: f32,
    /// Still being built; otherwise only the scaffold is taken down.
    pub open: bool,
    pub colour: Color,
    pub now: f64,
}

/// One side of a site: its middle, its direction outwards and its length.
struct Side {
    middle: Vector2,
    out: f32,
    long: f32,
}

impl Stage {
    /// The model whose walls can be cut off; asks for it when there is none yet.
    pub(super) fn growing(&mut self, model: usize) -> Option<usize> {
        let found = self.sites.growing.get(&model).copied();
        if found.is_none() {
            self.sites.wanted.insert(model);
        }
        found
    }

    fn pieces(&mut self) -> Option<Pieces> {
        if self.sites.pieces.is_none() {
            let look = |name: &str| self.look_names.get(name).map(|l| self.looks[*l].models.clone()).filter(|m| !m.is_empty());
            self.sites.pieces = Some(Pieces { bays: look("site/bay")?, piles: look("site/pile")?, stake: look("site/stake")?[0], rope: look("site/rope")?[0], crane: look("site/crane")?[0] });
        }
        self.sites.pieces.clone()
    }

    pub(super) fn draw_site(&mut self, view: &View, site: &Site) {
        let Some(pieces) = self.pieces() else { return };
        let facing = Basis::from_axis_angle(Vector3::UP, -(site.turn + PI));
        // From the plan of the building to the world, down to the ground.
        let spot = |stage: &Self, p: Vector2| {
            let q = site.place + facing * Vector3::new(p.x, 0.0, p.y);
            Vector3::new(q.x, stage.height_at(q.x, -q.z), q.z)
        };
        let Vector2 { x: w, y: d } = site.half;
        let sides: Vec<Side> = if site.round {
            let count = ((TAU * w / 9.0).round() as i32).clamp(6, 16);
            let long = 2.0 * w * (PI / count as f32).tan();
            (0..count).map(|i| i as f32 * TAU / count as f32).map(|a| Side { middle: Vector2::new(a.sin(), a.cos()) * w, out: a, long }).collect()
        } else {
            [(0.0, w), (FRAC_PI_2, d), (PI, w), (-FRAC_PI_2, d)].into_iter().map(|(a, half)| Side { middle: Vector2::new(a.sin() * w, a.cos() * d), out: a, long: half * 2.0 }).collect()
        };
        let plain = [0.5, 1.0, 0.0, 0.0];
        if site.open {
            self.draw_ropes(view, site, &pieces, &sides, spot, plain);
            self.draw_material(view, site, &pieces, &facing, spot, plain);
        }
        if site.height < LOW || w.min(d) < 2.6 || site.scaffold <= 0.0 {
            return;
        }
        let storeys = ((site.height * 0.82 / HIGH).round() as i32).clamp(1, STOREYS);
        let built = site.progress * site.height;
        for (s, side) in sides.iter().enumerate() {
            let count = ((side.long + 0.8) / WIDE).round().max(1.0);
            let step = (side.long / count).max(WIDE * 0.82);
            let along = Vector2::new(side.out.cos(), -side.out.sin());
            let away = Vector2::new(side.out.sin(), side.out.cos());
            for i in 0..count as i32 {
                let salt = 40 + s as u32 * 16 + i as u32;
                // A gap here and there keeps the view on the walls open.
                if count > 1.0 && chance(site.id, salt) < 0.24 {
                    continue;
                }
                let p = side.middle + along * ((i as f32 - (count - 1.0) / 2.0) * step) + away * (DEEP / 2.0 + 0.75);
                let foot = spot(self, p);
                if foot.y < self.water - 0.6 || (foot.y - site.place.y).abs() > HIGH {
                    continue;
                }
                let own = (storeys - i32::from(chance(site.id, salt + 100) < 0.4)).max(1);
                let base = foot.y.min(site.place.y);
                for storey in 0..own {
                    // Each storey is set up shortly before the walls reach it, and the highest comes down first.
                    let begins = storey as f32 * HIGH - 1.6 + chance(site.id, salt + 7 * storey as u32) * 1.2;
                    let up = ((built - begins) / 0.7).clamp(0.0, 1.0).min((site.scaffold * (own as f32 + 0.5) - storey as f32).clamp(0.0, 1.0));
                    if up <= 0.0 {
                        break;
                    }
                    let model = pieces.bays[(chance(site.id, salt * 5 + storey as u32) * pieces.bays.len() as f32) as usize];
                    let basis = facing * Basis::from_axis_angle(Vector3::UP, side.out) * Basis::from_scale(Vector3::new(step / WIDE, 0.25 + 0.75 * up, 1.0));
                    let place = Vector3::new(foot.x, base + storey as f32 * HIGH + (1.0 - up) * 1.1, foot.z);
                    self.models[model].draw(view, place, &basis, site.colour, [chance(site.id, salt), 1.0, 0.0, 0.0]);
                }
            }
        }
    }

    fn draw_ropes(&mut self, view: &View, site: &Site, pieces: &Pieces, sides: &[Side], spot: impl Fn(&Self, Vector2) -> Vector3, plain: [f32; 4]) {
        let colour = Color { a: 1.0, ..site.colour };
        for (s, side) in sides.iter().enumerate() {
            let parts = if site.round { 1 } else { (side.long / 11.0).ceil().max(1.0) as i32 };
            let along = Vector2::new(side.out.cos(), -side.out.sin());
            let away = Vector2::new(side.out.sin(), side.out.cos()) * 0.35;
            let ends: Vec<Vector3> = (0..=parts).map(|i| spot(self, side.middle + away + along * ((i as f32 / parts as f32 - 0.5) * (side.long + 0.7)))).collect();
            for (i, pair) in ends.windows(2).enumerate() {
                let (from, to) = (pair[0], pair[1]);
                if from.y.min(to.y) < self.water - 0.8 {
                    continue;
                }
                let salt = 300 + s as u32 * 8 + i as u32;
                let lean = Basis::from_axis_angle(Vector3::UP, chance(site.id, salt) * TAU);
                self.models[pieces.stake].draw(view, from, &lean, colour, plain);
                let way = to - from;
                let flat = Vector2::new(way.x, way.z).length().max(0.1);
                // Sheared, not turned, so that the rope hangs straight down on slopes too.
                let basis = Basis::from_cols(way, Vector3::UP, Vector3::new(-way.z, 0.0, way.x) / flat);
                self.models[pieces.rope].draw(view, (from + to) / 2.0, &basis, colour, plain);
            }
        }
    }

    /// Stacks that shrink away while the walls grow.
    fn draw_material(&mut self, view: &View, site: &Site, pieces: &Pieces, facing: &Basis, spot: impl Fn(&Self, Vector2) -> Vector3, plain: [f32; 4]) {
        let Vector2 { x: w, y: d } = site.half;
        if site.scaffold <= 0.0 || w.min(d) < 2.4 {
            return;
        }
        let colour = Color { a: 1.0, ..site.colour };
        let count = ((w * d * 4.0 / 46.0).round() as i32).clamp(2, 14);
        for i in 0..count {
            let salt = 500 + i as u32 * 6;
            let left = (((i + 1) as f32 / count as f32 * 0.85 + 0.12 - site.progress) / 0.05).clamp(0.0, 1.0).min(site.scaffold);
            if left <= 0.0 {
                continue;
            }
            // Spread evenly over the plan, away from its rim.
            let a = i as f32 * 2.399_963 + chance(site.id, 499) * TAU;
            let r = ((i as f32 + 0.6) / count as f32).sqrt();
            let square = if site.round { 0.62 } else { 0.62 / a.sin().abs().max(a.cos().abs()) };
            let p = Vector2::new(a.sin() * r * (w - 1.4).max(0.6), a.cos() * r * (d - 1.4).max(0.6)) * square.min(0.86);
            let model = pieces.piles[(chance(site.id, salt) * pieces.piles.len() as f32) as usize];
            let place = spot(self, p) + Vector3::UP * 0.12;
            if place.y < self.water {
                continue;
            }
            let basis = *facing * Basis::from_axis_angle(Vector3::UP, chance(site.id, salt + 1) * TAU) * Basis::from_scale(Vector3::new(1.0, mix(0.2, 1.0, left), 1.0));
            self.models[model].draw(view, place, &basis, colour, plain);
        }
        // Large walls need a crane. It turns slowly from the stacks to the wall and back.
        if w.min(d) > 11.0 && site.height > 11.0 && !site.round {
            let corner = Vector2::new(w + 1.0, d + 1.0) * Vector2::new(if chance(site.id, 31) < 0.5 { -1.0 } else { 1.0 }, 1.0);
            let place = spot(self, corner);
            if place.y > self.water && (place.y - site.place.y).abs() < 4.0 {
                let swing = (site.now * 0.23 + f64::from(chance(site.id, 33)) * 6.0).sin() as f32 * 0.7;
                let inwards = (-corner.x).atan2(-corner.y) + swing;
                let basis = *facing * Basis::from_axis_angle(Vector3::UP, inwards) * Basis::from_scale(Vector3::ONE * (site.height / 13.0).clamp(0.9, 1.5) * (0.3 + 0.7 * site.scaffold));
                self.models[pieces.crane].draw(view, place, &basis, colour, plain);
            }
        }
    }
}

#[godot_api(secondary)]
impl Stage {
    /// Names of models that are needed with walls that can be cut off.
    #[func]
    fn take_growing(&mut self) -> PackedStringArray {
        std::mem::take(&mut self.sites.wanted).into_iter().filter(|m| !self.sites.growing.contains_key(m)).map(|m| GString::from(&self.models[m].name)).collect()
    }

    /// Say which model shows another one while it is built.
    #[func]
    fn set_growing(&mut self, name: GString, growing: GString) {
        if let (Some(&model), Some(&other)) = (self.model_names.get(&name.to_string()), self.model_names.get(&growing.to_string())) {
            self.sites.growing.insert(model, other);
        }
    }
}
