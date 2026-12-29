//! What is painted onto the ground of a map besides its tiles: roads, puddles, broken edges, trodden earth.

use godot::classes::Image;
use godot::classes::image::Format;
use godot::prelude::*;

/// A picture of the whole map with the strength of three kinds of ground and of wetness.
#[derive(GodotClass)]
#[class(init, base = RefCounted)]
pub struct Cover {
    size: usize,
    /// Texels per unit.
    fine: f32,
    texels: Vec<u8>,
}

fn smooth(from: f32, to: f32, x: f32) -> f32 {
    let t = ((x - from) / (to - from)).clamp(0.0, 1.0);
    t * t * (3.0 - 2.0 * t)
}

/// Soft noise between -1 and 1; its bumps are about one unit wide.
pub fn ripple(x: f32, y: f32) -> f32 {
    let hash = |i: i32, j: i32| {
        let mut n = (i.wrapping_mul(374_761_393) as u32) ^ (j.wrapping_mul(668_265_263) as u32);
        n = (n ^ (n >> 13)).wrapping_mul(1_274_126_177);
        ((n ^ (n >> 16)) & 0xffff) as f32 / 32_767.5 - 1.0
    };
    let (i, j) = (x.floor(), y.floor());
    let (u, v) = (smooth(0.0, 1.0, x - i), smooth(0.0, 1.0, y - j));
    let (i, j) = (i as i32, j as i32);
    let low = hash(i, j) * (1.0 - u) + hash(i + 1, j) * u;
    let high = hash(i, j + 1) * (1.0 - u) + hash(i + 1, j + 1) * u;
    low * (1.0 - v) + high * v
}

/// How strong a shape is at a place: u to the right, v to the front, both from -1 to 1; w and d are half its size in units.
fn strength(shape: &str, u: f32, v: f32, w: f32, d: f32, noise: f32) -> f32 {
    let ends = |x: f32, half: f32, soft: f32| smooth(0.0, soft, (1.0 - x.abs()) * half);
    // A lane with ruts: x is the distance from its middle in units.
    let lane = |x: f32, half: f32| smooth(half, half - 1.2, x.abs() + noise * 0.5) * (0.62 + 0.38 * smooth(1.0, 0.2, (x.abs() - half * 0.5).abs()));
    let paved = |x: f32, half: f32| smooth(half, half - 0.5, x.abs() + noise * 0.2);
    match shape {
        "road" => lane(u * w + ripple(3.0, v * d / 9.0) * 0.8 * (1.0 - v * v), w * 0.72) * ends(v, d, 0.8),
        "path" => smooth(1.7, 0.5, (u * w + ripple(7.0, v * d / 7.0) * 1.0 * (1.0 - v * v)).abs() + noise * 0.4) * ends(v, d, 0.8),
        "fork" => {
            let along = (1.0 - v) * 0.5;
            let arm = 0.84 * (1.0 - along).powf(0.75) + 0.02;
            smooth(1.8, 0.6, (u.abs() - arm).abs() * w + noise * 0.5) * ends(v, d, 1.5)
        }
        "paved" => paved(u * w, w * 0.94) * ends(v, d, 0.5),
        // From the left to the back, around the corner that lies there.
        "bend" => {
            let r = ((u + 1.0) * w).hypot((v + 1.0) * d);
            paved(r - w * 0.94, w * 0.5)
        }
        "corner" => (paved((v - 0.5) * d, d * 0.5)).max(paved((u - 0.5) * w, w * 0.5) * smooth(1.0, 0.9, v)),
        "tee" => (paved((v - 0.5) * d, d * 0.5)).max(paved(u * w, w * 0.5) * smooth(1.0, 0.9, v)),
        "cross" => paved(u * w, w * 0.5).max(paved(v * d, d * 0.5)),
        "end" => paved(u * w, w * 0.94) * smooth(1.0, 0.92, v) * smooth(-1.0, -0.9, v),
        // A strip that is frayed on the left and broken off on the right.
        "edge" => {
            let side = u + ripple(11.0, v * d / 5.0) * 0.12;
            smooth(-0.42, -0.02, side + noise * 0.14) * smooth(0.20, 0.13, side + noise * 0.03) * smooth(0.0, 0.16, 1.0 - v.abs() + noise * 0.08)
        }
        "beach" => smooth(-0.8, 0.1, v + noise * 0.25) * smooth(1.0, 0.75, v + noise * 0.15) * ends(u, w, 1.5),
        "square" => ends(u, w, 1.6).min(ends(v, d, 1.6)) * (0.9 + noise * 0.1),
        "puddles" => smooth(0.10, 0.42, ripple(u * w / 3.6 + 40.0, v * d / 3.6) - 0.6 * (u * u + v * v)),
        // A soft spot.
        _ => smooth(1.0, 0.45, u.hypot(v) + noise * 0.28),
    }
}

#[godot_api]
impl Cover {
    #[func]
    fn begin(&mut self, side: f32) {
        self.size = (side.ceil() as usize).clamp(64, 2048);
        self.fine = self.size as f32 / side;
        self.texels = vec![0; self.size * self.size * 4];
    }

    /// Paint a shape into a channel. The place is in Godot's coordinates, the turn that of the map.
    #[func]
    fn stamp(&mut self, channel: i64, shape: GString, place: Vector3, turn: f32, width: f32, depth: f32, most: f32) {
        let shape = shape.to_string();
        let (x, z) = (place.x, -place.z);
        let (w, d) = (width.abs() / 2.0, depth.abs() / 2.0);
        let (sin, cos) = turn.sin_cos();
        let reach = w.hypot(d);
        let range = |middle: f32| ((((middle - reach) * self.fine).floor().max(0.0)) as usize, (((middle + reach) * self.fine).ceil().max(0.0) as usize).min(self.size));
        let ((x0, x1), (z0, z1)) = (range(x), range(z));
        for row in z0..z1 {
            for column in x0..x1 {
                let (east, north) = ((column as f32 + 0.5) / self.fine - x, (row as f32 + 0.5) / self.fine - z);
                let (u, v) = ((east * cos - north * sin) / w, (east * sin + north * cos) / d);
                if u.abs() > 1.0 || v.abs() > 1.0 {
                    continue;
                }
                let (px, pz) = (x + east, z + north);
                let noise = 0.6 * ripple(px * 0.55, pz * 0.55) + 0.4 * ripple(px * 1.3 + 50.0, pz * 1.3);
                let value = (strength(&shape, u, v, w, d, noise) * most * 255.0) as u8;
                let texel = &mut self.texels[(row * self.size + column) * 4 + channel.clamp(0, 3) as usize];
                *texel = (*texel).max(value);
            }
        }
    }

    /// First row in the south.
    #[func]
    fn image(&self) -> Option<Gd<Image>> {
        Image::create_from_data(self.size as i32, self.size as i32, false, Format::RGBA8, &PackedByteArray::from(self.texels.as_slice()))
    }
}

/// Earth that is trodden by those who walk on it. Two units per texel.
#[derive(Default)]
pub struct Wear {
    size: usize,
    now: Vec<f32>,
    /// What does not grow over: the surroundings of buildings.
    least: Vec<f32>,
    steps: u32,
}

const CELL: f32 = 2.0;
/// Trodden by one step, and what is left of it after ten seconds.
const STEP: f32 = 0.011;
const FADING: f32 = 0.978;

impl Wear {
    pub fn begin(&mut self, side: f32) {
        self.size = (side / CELL).ceil().max(16.0) as usize;
        self.now = vec![0.0; self.size * self.size];
        self.least = self.now.clone();
    }

    pub fn step(&mut self, x: f32, z: f32, weight: f32) {
        // Shared by the four nearest texels, so that slanted paths have no stairs.
        let (x, z) = (x / CELL - 0.5, z / CELL - 0.5);
        let (i, j) = (x.floor(), z.floor());
        let (u, v) = (x - i, z - j);
        if i < 0.0 || j < 0.0 || i as usize + 1 >= self.size || j as usize + 1 >= self.size {
            return;
        }
        let at = j as usize * self.size + i as usize;
        for (k, share) in [(at, (1.0 - u) * (1.0 - v)), (at + 1, u * (1.0 - v)), (at + self.size, (1.0 - u) * v), (at + self.size + 1, u * v)] {
            self.now[k] = (self.now[k] + STEP * weight * share).min(0.9);
        }
    }

    /// The trampled surroundings of a building.
    pub fn build(&mut self, x: f32, z: f32, turn: f32, w: f32, d: f32) {
        const AROUND: f32 = 5.0;
        let (sin, cos) = turn.sin_cos();
        let reach = w.hypot(d) + AROUND;
        let range = |middle: f32| (((middle - reach) / CELL).floor().max(0.0) as usize, (((middle + reach) / CELL).ceil().max(0.0) as usize).min(self.size));
        let ((x0, x1), (z0, z1)) = (range(x), range(z));
        for row in z0..z1 {
            for column in x0..x1 {
                let (east, north) = ((column as f32 + 0.5) * CELL - x, (row as f32 + 0.5) * CELL - z);
                let (u, v) = ((east * cos - north * sin).abs() - w, (east * sin + north * cos).abs() - d);
                let outside = u.max(0.0).hypot(v.max(0.0));
                let value = smooth(AROUND, 0.5, outside + 1.6 * ripple((x + east) * 0.23, (z + north) * 0.23)) * 0.72;
                let at = row * self.size + column;
                self.least[at] = self.least[at].max(value);
            }
        }
    }

    /// Lets grass grow again; call once per turn.
    pub fn grow(&mut self) {
        self.steps += 1;
        if self.steps.is_multiple_of(50) {
            for (now, least) in self.now.iter_mut().zip(&self.least) {
                *now *= FADING;
                // New buildings show their surroundings within half a minute.
                *now = if *now < *least { *now + (*least - *now).min(0.3) } else { *now };
            }
        }
    }

    pub fn settle(&mut self) {
        for (now, least) in self.now.iter_mut().zip(&self.least) {
            *now = now.max(*least);
        }
    }

    pub fn image(&self) -> Option<Gd<Image>> {
        let texels: Vec<u8> = self.now.iter().map(|v| (v * 255.0) as u8).collect();
        Image::create_from_data(self.size as i32, self.size as i32, false, Format::R8, &PackedByteArray::from(texels.as_slice()))
    }
}
