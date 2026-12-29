//! Units that stand behind a building, a tree or a hill are drawn a second time as an outline in the colour of their player.
//!
//! The picture card decides for every point whether something is in front of it, but drawing everybody twice would be
//! dear. So every building first marks the ground that it hides from the camera, and only those who stand there count.
use super::{STRIDE, Stage, View};
use godot::classes::geometry_instance_3d::ShadowCastingSetting;
use godot::prelude::*;

/// Side of the squares into which the ground is divided.
const CELL: f32 = 3.0;
/// Nothing hides more ground than this behind it, however flat the camera looks.
const FARTHEST: f32 = 60.0;
/// The ground is looked at in steps of this length, and only so many of them.
const HILL_STEP: f32 = 4.0;
const HILL_STEPS: i32 = 10;
/// What is lower hides nobody.
const LOWEST: f32 = 2.0;

struct Unit {
    model: usize,
    place: Vector3,
    data: [f32; STRIDE],
}

#[derive(Default)]
pub(super) struct Hidden {
    units: Vec<Unit>,
    /// For each square the picture in which it was hidden the last time.
    ground: Vec<u32>,
    side: usize,
    picture: u32,
}

impl Hidden {
    pub fn add_unit(&mut self, model: usize, place: Vector3, basis: &Basis, colour: Color, values: [f32; 4]) {
        let rows = basis.rows;
        let data = [
            rows[0].x, rows[0].y, rows[0].z, place.x, //
            rows[1].x, rows[1].y, rows[1].z, place.y, //
            rows[2].x, rows[2].y, rows[2].z, place.z, //
            colour.r, colour.g, colour.b, 1.0, //
            values[0], values[1], values[2], values[3],
        ];
        self.units.push(Unit { model, place, data });
    }

    fn begin(&mut self, side: f32) {
        let side = (side / CELL).ceil() as usize + 1;
        if side != self.side {
            (self.side, self.ground, self.picture) = (side, vec![0; side * side], 0);
        }
        self.picture += 1;
    }

    fn cell(&self, x: f32, z: f32) -> Option<usize> {
        let (x, z) = ((x / CELL).floor(), (z / CELL).floor());
        let within = x >= 0.0 && z >= 0.0 && x < self.side as f32 && z < self.side as f32;
        within.then(|| z as usize * self.side + x as usize)
    }

    /// Mark the ground behind something of this height and half width. `eye` and `place` have their north at -z.
    fn hide(&mut self, eye: Vector3, place: Vector3, height: f32, half: f32) {
        let away = Vector2::new(place.x - eye.x, place.z - eye.z);
        let distance = away.length().max(0.1);
        let away = away / distance;
        let above = eye.y - place.y - height;
        let length = if above > 0.0 { (distance * height / above).min(FARTHEST) } else { FARTHEST };
        let across = Vector2::new(-away.y, away.x);
        let (long, wide) = ((length / 2.0).ceil() as i32, (half / 2.0).ceil() as i32);
        for i in 0..=long {
            for j in -wide..=wide {
                let at = Vector2::new(place.x, place.z) + away * (i as f32 * 2.0) + across * (j as f32 * 2.0);
                if let Some(cell) = self.cell(at.x, -at.y) {
                    self.ground[cell] = self.picture;
                }
            }
        }
    }

    fn is_hidden(&self, place: Vector3, reach: f32) -> bool {
        [(0.0, 0.0), (reach, 0.0), (-reach, 0.0), (0.0, reach), (0.0, -reach)].iter().any(|(x, z)| self.cell(place.x + x, -place.z + z).is_some_and(|c| self.ground[c] == self.picture))
    }
}

impl Stage {
    pub(super) fn draw_hidden(&mut self, view: &View) {
        let mut hidden = std::mem::take(&mut self.hidden);
        if let Some(map) = self.map.as_ref().filter(|_| !hidden.units.is_empty()) {
            hidden.begin(map.size as f32 * 4.0);
            for spot in self.spots.iter().filter(|s| !s.moves && s.height > LOWEST) {
                // Crowns of trees are wider than their trunks.
                hidden.hide(view.eye, spot.place, spot.height, spot.half.length().max(spot.height * 0.3));
            }
            for unit in &hidden.units {
                if hidden.is_hidden(unit.place, self.models[unit.model].radius.min(8.0) * 0.5) || self.is_behind_hill(view.eye, unit.place) {
                    self.outline(unit);
                }
            }
        }
        hidden.units.clear();
        self.hidden = hidden;
    }

    /// Whether the ground between the eye and somebody is higher than the line of sight.
    fn is_behind_hill(&self, eye: Vector3, place: Vector3) -> bool {
        let way = eye - place;
        let step = HILL_STEP / Vector2::new(way.x, way.z).length().max(HILL_STEP);
        (1..=HILL_STEPS).map(|i| place + way * (step * i as f32).min(1.0)).any(|at| self.height_at(at.x, -at.z) > at.y)
    }

    fn outline(&mut self, unit: &Unit) {
        if self.models[unit.model].behind.is_none() {
            let model = &self.models[unit.model];
            let (Some(material), Some(shadow)) = (model.outline.clone(), &model.shadow) else { return };
            let (mesh, filled) = (shadow.multimesh.get_mesh(), shadow.filled);
            let mut layer = self.layer(mesh.as_ref(), Some(&material), ShadowCastingSetting::OFF);
            layer.filled = filled;
            self.models[unit.model].behind = Some(layer);
        }
        if let Some(layer) = self.models[unit.model].behind.as_mut().filter(|l| l.filled) {
            layer.buffer.extend_from_slice(&unit.data);
        }
    }
}
