//! The foam that ships leave behind on the water: a ribbon along the way that each of them has really taken.
use super::{Layer, Stage, View};
use godot::classes::geometry_instance_3d::ShadowCastingSetting;
use godot::classes::{Material, Mesh};
use godot::prelude::*;
use sim::obstacles::Id;
use std::collections::{HashMap, VecDeque};

/// Seconds until the water is smooth again.
const LASTS: f64 = 7.0;
/// Seconds between two points of a ribbon.
const STEP: f64 = 0.22;
/// A new point is also set after this way, so that ribbons have no corners where ships turn.
const FAR: f32 = 1.6;

/// Where the bow of a ship was.
#[derive(Clone, Copy, Debug)]
struct Point {
    place: Vector2,
    /// Direction in which the ship moved.
    along: Vector2,
    born: f64,
    /// Way of the ship up to here.
    way: f32,
    strength: f32,
}

#[derive(Debug)]
struct Wake {
    points: VecDeque<Point>,
    /// The bow at this moment.
    head: Point,
    half: Vector2,
}

#[derive(Default)]
pub(super) struct Wakes {
    layer: Option<Layer>,
    ships: HashMap<Id, Wake>,
}

/// Water does not keep the small jerks of a ship that turns: every point moves towards the middle of its neighbours. The bow stays where it is.
fn soften(points: &mut [Point]) {
    for _ in 0..4 {
        let mut before = points.first().copied();
        for at in 1..points.len().saturating_sub(1) {
            let (old, here, new) = (before.unwrap(), points[at], points[at + 1]);
            points[at].place = (old.place + here.place * 2.0 + new.place) * 0.25;
            points[at].along = (old.along + here.along * 2.0 + new.along) * 0.25;
            points[at].strength = (old.strength + here.strength * 2.0 + new.strength) * 0.25;
            before = Some(here);
        }
    }
}

impl Stage {
    /// A ship has moved: `bow` is the place of its bow, `along` its direction.
    pub(super) fn plough(&mut self, id: Id, bow: Vector3, along: Vector3, speed: f32, half: Vector2, now: f64) {
        let place = Vector2::new(bow.x, bow.z);
        let along = Vector2::new(along.x, along.z);
        let strength = ((speed - 0.5) / 9.0).clamp(0.0, 1.0);
        let fresh = Point { place, along, born: now, way: 0.0, strength };
        let wake = self.wakes.ships.entry(id).or_insert_with(|| Wake { points: VecDeque::new(), head: fresh, half });
        let moved = place - wake.head.place;
        let step = moved.length();
        // It was somewhere else in the meantime, or the match has been put back.
        if step > 12.0 || now < wake.head.born || now - wake.head.born > 1.0 {
            wake.points.clear();
        }
        // The bow of a ship that turns on the spot swings to the side and cuts no water.
        let ahead = if step > 0.01 { (moved.dot(along) / step).clamp(0.0, 1.0) } else { 1.0 };
        let strength = wake.head.strength + (strength * ahead.powi(4) - wake.head.strength) * (((now - wake.head.born) * 5.0) as f32).clamp(0.0, 1.0);
        wake.head = Point { way: wake.head.way + step, strength, ..fresh };
        if wake.points.back().is_none_or(|last| now - last.born >= STEP || last.place.distance_to(place) >= FAR) {
            wake.points.push_back(wake.head);
        }
    }

    pub(super) fn draw_wakes(&mut self, view: &View, now: f64) {
        let mut wakes = std::mem::take(&mut self.wakes);
        wakes.ships.retain(|_, wake| {
            while wake.points.front().is_some_and(|p| now - p.born > LASTS || now < p.born - 1.0) {
                wake.points.pop_front();
            }
            !wake.points.is_empty()
        });
        if let Some(layer) = &mut wakes.layer {
            let mut ships: Vec<_> = wakes.ships.iter().collect();
            ships.sort_unstable_by_key(|(id, _)| **id);
            for (_, wake) in ships {
                let head = wake.head;
                let mut points: Vec<Point> = wake.points.iter().copied().chain((head.born > wake.points.back().map_or(0.0, |p| p.born)).then_some(head)).collect();
                soften(&mut points);
                for pair in points.windows(2) {
                    let (old, new) = (pair[0], pair[1]);
                    let middle = (old.place + new.place) * 0.5;
                    if !view.sees(Vector3::new(middle.x, self.water, middle.y), 14.0) {
                        continue;
                    }
                    let age = |p: Point| (now - p.born) as f32;
                    // The shader puts the corners where they belong, see wake.gdshader.
                    layer.buffer.extend_from_slice(&[
                        old.place.x, new.place.x, old.along.x, self.water, //
                        old.place.y, new.place.y, old.along.y, 0.0, //
                        age(old), age(new), wake.half.x, 0.0, //
                        old.strength, new.strength, wake.half.y, 0.0, //
                        head.way - old.way, head.way - new.way, new.along.x, new.along.y,
                    ]);
                }
            }
            layer.upload();
        }
        self.wakes = wakes;
    }
}

#[godot_api(secondary)]
impl Stage {
    /// How the foam behind ships looks. The mesh is a square from -1 to 1 on the ground, divided a few times along the way.
    #[func]
    fn set_wakes(&mut self, mesh: Gd<Mesh>, material: Gd<Material>) {
        if self.wakes.layer.is_none() {
            let layer = self.layer(Some(&mesh), Some(&material), ShadowCastingSetting::OFF);
            self.wakes.layer = Some(layer);
        }
    }
}
