//! Smooth random numbers for every place.
use crate::random::Random;
use crate::vector::{Number, Vec2, vec2};

fn ease(t: f64) -> f64 {
    t * t * t * (t * (t * 6.0 - 15.0) + 10.0)
}

/// The step of the grid before a coordinate, the one after it and the way from the first one.
fn steps(value: f64, count: usize) -> (usize, usize, f64) {
    let step = value.floor().rem_euclid(count as f64);
    (step as usize, (step as usize + 1) % count, value - step)
}

/// Noise on a plane. It repeats itself outside of zero to one.
pub struct Noise {
    count: usize,
    directions: Vec<Vec2>,
}

impl Noise {
    /// `frequency` says how many waves fit between zero and one.
    pub fn new(random: &Random, frequency: impl Number) -> Self {
        let count = frequency.number().floor() as usize;
        let direction = |_| {
            let angle = random.angle();
            vec2(libm::cos(angle), libm::sin(angle))
        };
        Self {
            count,
            directions: (0..count * count).map(direction).collect(),
        }
    }

    /// From zero to one.
    pub fn at(&self, x: f64, y: f64) -> f64 {
        let (x0, x1, dx) = steps(x * self.count as f64, self.count);
        let (y0, y1, dy) = steps(y * self.count as f64, self.count);
        let part = |x: usize, y: usize, dx: f64, dy: f64| self.directions[x * self.count + y].dot(vec2(dx, dy));
        let row = |y: usize, dy: f64| {
            let (left, right) = (part(x0, y, dx, dy), part(x1, y, dx - 1.0, dy));
            left + ease(dx) * (right - left)
        };
        let (a, b) = (row(y0, dy), row(y1, dy - 1.0));
        (a + ease(dy) * (b - a)) * 0.5 + 0.5
    }
}
