//! Trees whose last wood has been taken: they tip over, lie there for a while and sink into the ground.

use super::{MARGIN, Stage, View, chance, flags, pick, plan};
use crate::painter::Shown;
use godot::prelude::*;
use std::f32::consts::{PI, TAU};

const FALLING: f32 = 1.7;
const LYING: f32 = 9.0;
const SINKING: f32 = 5.0;

pub(super) struct Felled {
    look: usize,
    tree: Shown,
    since: f64,
    landed: bool,
    /// Where it falls, as an angle.
    way: f32,
    /// Bushes have no trunk that could tip over.
    bush: bool,
}

impl Stage {
    /// Compare the old picture with the new one: which trees are gone?
    pub(super) fn watch_trees(&mut self, new: &[Shown], now: f64) {
        for tree in &self.frame.shown {
            let sort = &self.frame.sorts[usize::from(tree.sort)];
            if !sort.kind.starts_with("gaia/tree/") || tree.flags & flags::FOGGED != 0 || new.binary_search_by_key(&tree.id, |s| s.id).is_ok() {
                continue;
            }
            let Some(look) = self.sort_looks.get(usize::from(tree.sort)).copied().flatten() else { continue };
            let bush = sort.kind.contains("bush");
            let way = if bush { 0.0 } else { self.free_side(tree, new) };
            self.felled.push(Felled { look, tree: *tree, since: now, landed: false, way, bush });
            if !bush {
                self.creaks.push(Vector3::new(tree.to[0], tree.to[1], -tree.to[2]));
            }
        }
    }

    /// The direction in which least stands in the way of a falling tree.
    fn free_side(&self, tree: &Shown, all: &[Shown]) -> f32 {
        const REACH: f32 = 16.0;
        let near: Vec<(f32, f32, f32)> = all
            .iter()
            .filter_map(|other| {
                let (x, z) = (other.to[0] - tree.to[0], other.to[2] - tree.to[2]);
                let sort = &self.frame.sorts.get(usize::from(other.sort)).filter(|s| !s.moves && other.id != tree.id)?;
                let wide = plan(sort).0.length();
                (x.hypot(z) < REACH + wide).then_some((x, z, wide.max(2.0)))
            })
            .collect();
        let begin = chance(tree.id, 33) * TAU;
        let blocked = |way: f32| -> f32 {
            [0.35, 0.65, 1.0].iter().map(|share| {
                let (x, z) = (way.sin() * REACH * share, -way.cos() * REACH * share);
                near.iter().map(|n| (1.0 - ((n.0 - x).hypot(n.1 - z) - n.2) / 5.0).clamp(0.0, 1.0)).sum::<f32>()
            }).sum()
        };
        (0..12).map(|i| begin + i as f32 * TAU / 12.0).min_by(|a, b| blocked(*a).total_cmp(&blocked(*b))).unwrap_or(begin)
    }

    pub(super) fn draw_felled(&mut self, view: &View, now: f64) {
        let mut felled = std::mem::take(&mut self.felled);
        felled.retain_mut(|one| {
            let age = (now - one.since) as f32;
            let Some(model) = pick(&self.looks[one.look].models, one.tree.looks, 2) else { return false };
            let look = &self.looks[one.look];
            let id = one.tree.looks;
            let [x, y, z] = one.tree.to;
            let scale = look.scale * (1.0 + (chance(id, 9) - 0.5) * look.scale_spread);
            let turn = if look.turns_freely { chance(id, 11) * TAU } else { one.tree.turn_to };
            let height = self.models[model].height * scale;
            let place = Vector3::new(x, y, -z);
            let way = one.way;
            let along = Vector3::new(way.sin(), 0.0, way.cos());
            // It comes to rest on the ground, which may rise or fall below its crown.
            let tip = place + along * height * 0.8;
            let rest = PI * 0.5 - ((self.height_at(tip.x, -tip.z) - y) / (height * 0.8).max(1.0)).atan().clamp(-0.6, 0.9);
            let fallen = (age / FALLING).min(1.0);
            let bounce = if age > FALLING { let since = age - FALLING; (since * 11.0).sin().abs() * 0.05 * (-since * 5.0).exp() } else { 0.0 };
            // The crown holds the trunk a little above the ground.
            let angle = if one.bush { 0.0 } else { (rest * 0.95) * fallen.powf(2.6) - bounce };
            let sunk = ((age - if one.bush { 0.0 } else { FALLING + LYING }) / SINKING).max(0.0);
            let deep = sunk * sunk * height * if one.bush { 1.0 } else { 0.4 };
            let basis = Basis::from_axis_angle(Vector3::UP.cross(along).normalized(), angle) * Basis::from_axis_angle(Vector3::UP, -(turn + PI)).scaled(Vector3::ONE * scale);
            if view.sees(place + along * height * 0.4, height + MARGIN) {
                let mut colour = Color::WHITE;
                colour.a = 1.0;
                self.models[model].draw(view, place - Vector3::UP * deep, &basis, colour, [chance(id, 13), 1.0, 1.0, 0.0]);
            }
            if !one.bush && !one.landed && fallen >= 1.0 {
                one.landed = true;
                let middle = place + along * height * 0.6;
                let middle = Vector3::new(middle.x, self.height_at(middle.x, -middle.z), middle.z);
                self.burst("tree.lands", middle, Basis::from_axis_angle(Vector3::UP, way), (height / 14.0).clamp(0.5, 1.6), Vector2::ONE, id, now);
            }
            sunk < 1.0
        });
        self.felled = felled;
    }
}

#[godot_api(secondary)]
impl Stage {
    /// Where trees have begun to fall since the last question.
    #[func]
    fn take_creaks(&mut self) -> PackedVector3Array {
        std::mem::take(&mut self.creaks).into_iter().collect()
    }
}
