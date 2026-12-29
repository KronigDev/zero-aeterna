//! Fire, smoke, dust, sparks and everything else that flies about without belonging to the match.
//!
//! What burns or smokes for a long time needs no memory: where every spark of it is follows from the time alone. Only what
//! stays behind something that moves, or bursts forth once, is remembered until it is gone.
use super::{Layer, Stage, View, chance, mix};
use godot::classes::geometry_instance_3d::ShadowCastingSetting;
use godot::classes::{Material, Mesh, OmniLight3D};
use godot::prelude::*;
use serde::Deserialize;
use std::collections::HashMap;
use std::f32::consts::TAU;

/// Nothing is drawn beyond this number, the nearest come first.
const MOST: usize = 7000;
const MOST_LIVE: usize = 2500;
const LIGHTS: usize = 10;
/// Fires are heard as far as this.
const HEARD: f32 = 60.0;

type Range = [f32; 2];

/// One kind of thing that an effect throws into the air.
#[derive(Clone, Debug, Deserialize)]
#[serde(default, deny_unknown_fields)]
struct Spray {
    /// 0 smoke, 1 dust, 2 flame of a torch, 3 flame of a camp fire, 4 small things.
    sheet: u8,
    /// First picture of the small things and number of them to choose from.
    cell: u8,
    cells: u8,
    /// How many begin per second, or how many there are all the time, or how many burst forth at once.
    rate: f32,
    steady: u32,
    burst: u32,
    life: Range,
    /// Box in which they begin, around the place of the effect.
    from: [Range; 3],
    speed: [Range; 3],
    /// Away from the middle.
    out: Range,
    force: [f32; 3],
    /// Share of its speed that it loses per second.
    drag: f32,
    size: Range,
    grow: f32,
    turn: Range,
    spin: Range,
    colours: [[f32; 3]; 2],
    alpha: f32,
    /// Shares of its life in which it appears and vanishes.
    rise: f32,
    fall: f32,
    /// 1 adds light, 0 covers what is behind.
    glow: f32,
    /// How bright it is by itself; without it the sun has to shine on it.
    bright: f32,
    wind: f32,
    sway: f32,
    /// Drawn out along its way.
    stretch: f32,
    upright: bool,
    /// Softly fades where it meets the ground, over this length.
    soft: f32,
    /// Takes the colour of the ground it comes from.
    earth: f32,
}

impl Default for Spray {
    fn default() -> Self {
        Self {
            sheet: 0, cell: 0, cells: 1, rate: 0.0, steady: 0, burst: 0, life: [1.0, 1.0], from: [[0.0; 2]; 3], speed: [[0.0; 2]; 3], out: [0.0; 2], force: [0.0; 3], drag: 0.0,
            size: [1.0, 1.0], grow: 0.0, turn: [0.0; 2], spin: [0.0; 2], colours: [[1.0; 3]; 2], alpha: 1.0, rise: 0.1, fall: 0.5, glow: 0.0, bright: 0.0, wind: 0.0, sway: 0.0,
            stretch: 0.0, upright: false, soft: 0.6, earth: 0.0,
        }
    }
}

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct Glow {
    colour: [f32; 3],
    energy: f32,
    range: f32,
    #[serde(default)]
    height: f32,
}

#[derive(Clone, Debug, Default, Deserialize)]
#[serde(default, deny_unknown_fields)]
struct Effect {
    sprays: Vec<Spray>,
    light: Option<Glow>,
    /// How loud its fire is.
    heard: f32,
    /// Beyond this distance it is not worth the effort.
    far: f32,
    /// The box is measured in halves of the ground plan of what it belongs to.
    wide: bool,
}

/// When an effect on a model is to be seen.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(super) enum When {
    Always,
    /// Only while somebody is trained or something researched there.
    Working,
    /// While it moves.
    Moving,
}

#[derive(Clone, Copy, Debug)]
pub(super) struct Attached {
    pub(super) effect: usize,
    pub(super) place: Vector3,
    pub(super) size: f32,
    when: When,
}

/// Something that is on its way and does not depend on its origin any more.
struct Live {
    spray: (usize, usize),
    born: f64,
    life: f32,
    place: Vector3,
    speed: Vector3,
    size: f32,
    seed: u32,
    earth: Color,
}

/// An effect that ends by itself, such as the dust of a fallen house.
struct Lasting {
    source: Source,
    since: f64,
    until: f64,
}

/// Where an effect comes from.
#[derive(Clone, Copy)]
pub(super) struct Source {
    pub effect: usize,
    pub place: Vector3,
    /// Direction, only turned about the upright axis.
    pub basis: Basis,
    pub size: f32,
    pub half: Vector2,
    pub seed: u32,
    /// Share of it that is there.
    pub strength: f32,
}

#[derive(Default)]
pub(super) struct Effects {
    kinds: Vec<Effect>,
    numbers: HashMap<String, usize>,
    layer: Option<Layer>,
    live: Vec<Live>,
    lasting: Vec<Lasting>,
    drawn: Vec<(f32, [f32; super::STRIDE])>,
    lights: Vec<Gd<OmniLight3D>>,
    /// Fires in the picture: distance, place, number of the effect, brightness.
    fires: Vec<(f32, Vector3, usize, f32)>,
    /// Loudness of the fires around the ear, and where the nearest one is.
    pub loud: f32,
    pub nearest: Vector3,
    /// Colour of every kind of ground of the map.
    grounds: Vec<Color>,
}

fn between(range: Range, share: f32) -> f32 {
    mix(range[0], range[1], share)
}

/// How far something has come after some time while the air slows it down.
fn way(speed: Vector3, force: Vector3, drag: f32, age: f32) -> Vector3 {
    if drag > 0.0 {
        let slowed = (1.0 - (-drag * age).exp()) / drag;
        speed * slowed + force * ((age - slowed) / drag)
    } else {
        speed * age + force * (0.5 * age * age)
    }
}

impl Spray {
    fn begin(&self, source: &Source, wide: bool, seed: u32) -> (Vector3, Vector3) {
        let c = |salt: u32| chance(seed, salt);
        let mut from = Vector3::new(between(self.from[0], c(101)), between(self.from[1], c(102)), between(self.from[2], c(103)));
        if wide {
            from.x *= source.half.x / source.size;
            from.z *= source.half.y / source.size;
        }
        let mut speed = Vector3::new(between(self.speed[0], c(104)), between(self.speed[1], c(105)), between(self.speed[2], c(106)));
        if self.out[1] > 0.0 {
            let a = c(107) * TAU;
            let away = if wide && from.x.hypot(from.z) > 0.1 { Vector3::new(from.x, 0.0, from.z).normalized() } else { Vector3::new(a.sin(), 0.0, a.cos()) };
            speed += away * between(self.out, c(108));
        }
        (source.place + source.basis * (from * source.size), source.basis * speed * source.size.sqrt())
    }
}

impl Effects {
    fn data(&mut self, view: &View, spray: &Spray, place: Vector3, speed: Vector3, age: f32, life: f32, size: f32, seed: u32, earth: Color, now: f64) {
        let c = |salt: u32| chance(seed, salt);
        let share = (age / life).clamp(0.0, 1.0);
        let force = Vector3::from_array(spray.force);
        let mut at = place + way(speed, force, spray.drag, age);
        if spray.wind > 0.0 {
            at += WIND * spray.wind * age * (age / (age + 1.5));
        }
        if spray.sway > 0.0 {
            let t = age * (0.8 + c(120)) + c(121) * TAU;
            at += Vector3::new(t.sin(), (t * 1.7).sin() * 0.3, (t * 0.83 + 1.0).cos()) * spray.sway * share.sqrt();
        }
        let size = between(spray.size, c(109)) * size + spray.grow * age * size.sqrt();
        if size <= 0.001 || !view.sees(at, size) {
            return;
        }
        let depth = view.eye.distance_squared_to(at);
        let mut alpha = spray.alpha;
        if spray.steady == 0 {
            alpha *= if spray.rise > 0.0 { (share / spray.rise).min(1.0) } else { 1.0 } * if spray.fall > 0.0 { ((1.0 - share) / spray.fall).min(1.0) } else { 1.0 };
        }
        if alpha <= 0.003 {
            return;
        }
        let k = c(110);
        let mut colour = Color::from_rgb(mix(spray.colours[0][0], spray.colours[1][0], k), mix(spray.colours[0][1], spray.colours[1][1], k), mix(spray.colours[0][2], spray.colours[1][2], k));
        if spray.earth > 0.0 {
            colour = colour.lerp(earth, f64::from(spray.earth));
        }
        let turn = between(spray.turn, c(111)) + between(spray.spin, c(112)) * age;
        let frame = match spray.sheet {
            0 | 1 => share * 62.99,
            2 | 3 => ((now * f64::from(16.0 + 5.0 * c(113)) + f64::from(c(114) * 32.0)) % 32.0) as f32,
            _ => f32::from(spray.cell) + (c(115) * f32::from(spray.cells)).floor(),
        };
        let mut along = Vector3::ZERO;
        if spray.upright {
            along = Vector3::UP + Vector3::new((now as f32 * 1.3 + c(116) * TAU).sin() * 0.06 + WIND.x * 0.10, 0.0, WIND.z * 0.10);
        } else if spray.stretch > 0.0 {
            let v = if spray.drag > 0.0 { speed * (-spray.drag * age).exp() + force * ((1.0 - (-spray.drag * age).exp()) / spray.drag) } else { speed + force * age };
            along = v * spray.stretch;
        }
        self.drawn.push((depth, [
            size, frame, along.x, at.x, //
            turn, f32::from(spray.sheet), along.y, at.y, //
            spray.glow, spray.bright, along.z, at.z, //
            colour.r, colour.g, colour.b, alpha, //
            spray.soft, c(117), f32::from(u8::from(spray.upright)), 0.0,
        ]));
    }
}

/// Where the wind blows; the leaves move with it as well.
const WIND: Vector3 = Vector3::new(0.85, 0.0, 0.40);

impl Stage {
    pub(super) fn effect(&self, name: &str) -> Option<usize> {
        self.effects.numbers.get(name).copied()
    }

    /// Colour of the dust at a place.
    pub(super) fn earth_at(&self, place: Vector3) -> Color {
        let fallback = Color::from_rgb(0.42, 0.35, 0.26);
        let Some(map) = &self.map else { return fallback };
        let at = |v: f32| ((v / 4.0).max(0.0) as usize).min(map.size - 1);
        self.effects.grounds.get(usize::from(map.tiles[at(-place.z) * map.size + at(place.x)])).copied().unwrap_or(fallback)
    }

    /// An effect that goes on by itself, as it looks at this moment.
    pub(super) fn show_effect(&mut self, view: &View, source: &Source, since: f64, until: f64, now: f64) {
        let share = if self.particles > 0.0 { self.particles } else { return };
        let mut effects = std::mem::take(&mut self.effects);
        if let Some(effect) = effects.kinds.get(source.effect).cloned() {
            let distance = view.eye.distance_to(source.place);
            let far = if effect.far > 0.0 { effect.far } else { 260.0 } * view.detail;
            if distance < far {
                // Far away less of it is enough.
                let strength = source.strength * share * ((far - distance) / (far * 0.25)).clamp(0.0, 1.0);
                let earth = if effect.sprays.iter().any(|s| s.earth > 0.0) { self.earth_at(source.place) } else { Color::WHITE };
                for (i, spray) in effect.sprays.iter().enumerate() {
                    let seed = source.seed.wrapping_mul(31).wrapping_add(i as u32 * 977);
                    // What burns goes out within a second and a half, what has risen from it is still there for a while.
                    let left = if until.is_finite() { ((until - now) / 1.5).clamp(0.0, 1.0) as f32 } else { 1.0 };
                    for k in 0..if left > 0.0 { spray.steady } else { 0 } {
                        let own = seed.wrapping_add(k * 13);
                        let (place, speed) = spray.begin(source, effect.wide, own);
                        effects.data(view, spray, place, speed, 0.0, 1.0, source.size * (0.35 + 0.65 * source.strength) * (0.25 + 0.75 * left), own, earth, now);
                    }
                    if spray.rate <= 0.0 {
                        continue;
                    }
                    let area = if effect.wide { (source.half.x * source.half.y / 60.0).clamp(0.25, 5.0) } else { 1.0 };
                    let rate = f64::from(spray.rate * area);
                    let phase = f64::from(chance(seed, 1));
                    let last = (now.min(until) * rate + phase).floor() as i64;
                    let first = ((now - f64::from(spray.life[1])).max(since) * rate + phase).ceil() as i64;
                    for n in first..=last {
                        let own = seed.wrapping_add((n as u32).wrapping_mul(0x9E37_79B1));
                        if chance(own, 2) > strength {
                            continue;
                        }
                        let age = (now - (n as f64 - phase) / rate) as f32;
                        let life = between(spray.life, chance(own, 3));
                        if age < 0.0 || age >= life {
                            continue;
                        }
                        let (place, speed) = spray.begin(source, effect.wide, own);
                        effects.data(view, spray, place, speed, age, life, source.size, own, earth, now);
                    }
                }
                if let Some(light) = effect.light.as_ref().filter(|_| now < until) {
                    effects.fires.push((distance, source.place + Vector3::UP * light.height * source.size, source.effect, source.strength * source.size.sqrt()));
                }
            }
            if effect.heard > 0.0 && now < until {
                let away = source.place.distance_to(self.ear) / HEARD;
                let loud = effect.heard * source.strength * source.size.sqrt() * (1.0 - away).max(0.0).powi(2);
                if loud > effects.loud {
                    effects.nearest = source.place;
                }
                effects.loud = effects.loud.max(loud) + effects.loud.min(loud) * 0.3;
            }
        }
        self.effects = effects;
    }

    /// Throw something into the air once. It stays where it is when its origin moves on.
    pub(super) fn burst(&mut self, name: &str, place: Vector3, basis: Basis, size: f32, half: Vector2, seed: u32, now: f64) {
        let Some(number) = self.effect(name) else { return };
        if self.particles <= 0.0 || self.effects.live.len() > MOST_LIVE {
            return;
        }
        let earth = self.earth_at(place);
        let source = Source { effect: number, place, basis, size, half, seed, strength: 1.0 };
        let effect = self.effects.kinds[number].clone();
        for (i, spray) in effect.sprays.iter().enumerate() {
            for k in 0..(spray.burst as f32 * self.particles.min(1.0)).ceil() as u32 {
                let own = seed.wrapping_add((now * 1000.0) as u32).wrapping_mul(977).wrapping_add(i as u32 * 7919 + k * 13);
                let (place, speed) = spray.begin(&source, effect.wide, own);
                self.effects.live.push(Live { spray: (number, i), born: now, life: between(spray.life, chance(own, 3)), place, speed, size, seed: own, earth });
            }
        }
    }

    /// Let an effect go on for some seconds.
    pub(super) fn begin_effect(&mut self, name: &str, source: Source, since: f64, until: f64) {
        if let Some(effect) = self.effect(name) {
            self.keep_effect(Source { effect, ..source }, since, until);
        }
    }

    pub(super) fn keep_effect(&mut self, source: Source, since: f64, until: f64) {
        self.effects.lasting.push(Lasting { source, since, until });
    }

    /// The effects that belong to a model.
    pub(super) fn show_attached(&mut self, view: &View, attached: &[Attached], place: Vector3, basis: &Basis, half: Vector2, id: u32, working: bool, moving: bool, now: f64) {
        for (i, one) in attached.iter().enumerate() {
            if one.when == When::Working && !working || one.when == When::Moving && !moving {
                continue;
            }
            let seed = id.wrapping_mul(17).wrapping_add(i as u32 * 101);
            let source = Source { effect: one.effect, place: place + *basis * one.place, basis: Basis::IDENTITY, size: one.size, half, seed, strength: 1.0 };
            self.show_effect(view, &source, f64::NEG_INFINITY, f64::INFINITY, now);
        }
    }

    /// Smoke rises from what is badly damaged, and in the end it burns.
    pub(super) fn show_damage(&mut self, view: &View, model: usize, place: Vector3, basis: &Basis, half: Vector2, id: u32, health: f32, now: f64) {
        const SMOKES: f32 = 0.60;
        const BURNS: f32 = 0.42;
        if health > SMOKES || health <= 0.0 {
            return;
        }
        let spots = self.models[model].spots.clone();
        let (Some(smoke), Some(fire)) = (self.effect("damage.smoke"), self.effect("damage.fire")) else { return };
        // The larger, the more fires; each begins at a health of its own.
        let count = ((half.x * half.y).sqrt() * 0.7).round().clamp(2.0, 9.0) as usize;
        let size = (half.x.min(half.y) / 7.0).clamp(0.45, 1.25);
        for (i, spot) in spots.iter().take(count).enumerate() {
            let own = (i as f32 + 0.5) / count as f32;
            let place = place + *basis * *spot;
            let seed = id.wrapping_mul(29).wrapping_add(i as u32 * 71);
            for (effect, begins, all) in [(smoke, SMOKES, 0.30), (fire, BURNS, 0.10)] {
                let strength = ((mix(begins, all, own) - health) / 0.08).clamp(0.0, 1.0);
                if strength > 0.0 {
                    let source = Source { effect, place, basis: Basis::IDENTITY, size: size * (0.8 + 0.5 * chance(seed, 5)), half, seed, strength };
                    self.show_effect(view, &source, f64::NEG_INFINITY, f64::INFINITY, now);
                }
            }
        }
    }

    /// Everything that flies about on its own, then hand all of it to the graphics card.
    pub(super) fn finish_effects(&mut self, view: &View, now: f64) {
        self.effects.lasting.retain(|l| now < l.until + 20.0);
        for i in 0..self.effects.lasting.len() {
            let Lasting { source, since, until } = &self.effects.lasting[i];
            let (source, since, until) = (*source, *since, *until);
            self.show_effect(view, &source, since, until, now);
        }
        let mut effects = std::mem::take(&mut self.effects);
        let live = std::mem::take(&mut effects.live);
        let kinds = std::mem::take(&mut effects.kinds);
        effects.live = live.into_iter().filter(|l| now < l.born + f64::from(l.life) && now >= l.born - 1.0).collect();
        let live = std::mem::take(&mut effects.live);
        for one in &live {
            let Some(spray) = kinds.get(one.spray.0).and_then(|e| e.sprays.get(one.spray.1)) else { continue };
            effects.data(view, spray, one.place, one.speed, (now - one.born).max(0.0) as f32, one.life, one.size, one.seed, one.earth, now);
        }
        effects.live = live;
        // What is behind has to be drawn first.
        effects.drawn.sort_unstable_by(|a, b| b.0.total_cmp(&a.0));
        if let Some(layer) = &mut effects.layer {
            let skip = effects.drawn.len().saturating_sub(MOST);
            for (_, data) in &effects.drawn[skip..] {
                layer.buffer.extend_from_slice(data);
            }
            layer.upload();
        }
        effects.drawn.clear();
        effects.fires.sort_unstable_by(|a, b| a.0.total_cmp(&b.0));
        while effects.lights.len() < LIGHTS && effects.fires.len() > effects.lights.len() {
            let mut light = OmniLight3D::new_alloc();
            light.set_shadow(false);
            self.base_mut().add_child(&light);
            effects.lights.push(light);
        }
        for (i, light) in effects.lights.iter_mut().enumerate() {
            let Some((distance, place, number, strength)) = effects.fires.get(i).copied() else {
                light.set_visible(false);
                continue;
            };
            let Some(glow) = kinds.get(number).and_then(|k| k.light.as_ref()) else { continue };
            // The last ones in the row shine less, so that nobody sees when they take turns.
            let reach = effects.fires.get(LIGHTS).map_or(1.0, |f| ((f.0 - distance) / 12.0).clamp(0.0, 1.0));
            let t = now as f32;
            let flicker = 0.86 + 0.09 * (t * 9.1 + place.x).sin() * (t * 5.3 + place.z).sin() + 0.05 * (t * 23.0 + place.x * 3.0).sin();
            light.set_visible(true);
            light.set_position(place);
            light.set_color(Color::from_rgb(glow.colour[0], glow.colour[1], glow.colour[2]));
            light.set_param(godot::classes::light_3d::Param::ENERGY, glow.energy * strength * flicker * reach);
            light.set_param(godot::classes::light_3d::Param::RANGE, glow.range * strength.max(0.5));
        }
        effects.fires.clear();
        effects.kinds = kinds;
        self.effects = effects;
    }

    pub(super) fn attach(&self, list: Option<Variant>) -> Vec<Attached> {
        let list = list.and_then(|v| v.try_to::<VarArray>().ok()).unwrap_or_default();
        list.iter_shared().filter_map(|entry| {
            let entry = entry.try_to::<VarDictionary>().ok()?;
            let effect = self.effect(&entry.get("effect")?.to_string())?;
            let when = match entry.get("when").map(|w| w.to_string()).as_deref() {
                Some("working") => When::Working,
                Some("moving") => When::Moving,
                _ => When::Always,
            };
            Some(Attached { effect, place: entry.get("place").and_then(|p| p.try_to().ok()).unwrap_or(Vector3::ZERO), size: super::number(&entry, "size", 1.0), when })
        }).collect()
    }
}

#[godot_api(secondary)]
impl Stage {
    /// Take over all effects from their description. Returns what is wrong with it.
    #[func]
    fn set_effects(&mut self, text: GString, mesh: Gd<Mesh>, material: Gd<Material>) -> GString {
        let kinds: HashMap<String, Effect> = match serde_json::from_str(&text.to_string()) {
            Ok(kinds) => kinds,
            Err(error) => return GString::from(&error.to_string()),
        };
        self.effects.numbers.clear();
        self.effects.kinds.clear();
        for (name, effect) in kinds {
            self.effects.numbers.insert(name, self.effects.kinds.len());
            self.effects.kinds.push(effect);
        }
        if self.effects.layer.is_none() {
            let layer = self.layer(Some(&mesh), Some(&material), ShadowCastingSetting::OFF);
            self.effects.layer = Some(layer);
        }
        GString::new()
    }

    #[func]
    fn has_effect(&self, name: GString) -> bool {
        self.effect(&name.to_string()).is_some()
    }

    /// Colour of the dust of every kind of ground, in the order of the map.
    #[func]
    fn set_grounds(&mut self, colours: PackedColorArray) {
        self.effects.grounds = colours.to_vec();
    }

    /// How loud the fires around the ear are, and where the nearest is.
    #[func]
    fn fire_heard(&self) -> Vector4 {
        let Vector3 { x, y, z } = self.effects.nearest;
        Vector4::new(x, y, z, self.effects.loud)
    }
}
