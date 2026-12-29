//! Places on the map as ordinary numbers. Only basic arithmetic and square roots are used, which give the same result
//! on every machine.
use serde::{Deserialize, Serialize};
use sim::fixed::{Fixed, Vec2, sin_cos};

#[derive(Clone, Copy, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct Place {
    pub x: f64,
    pub z: f64,
}

pub fn number(value: Fixed) -> f64 {
    f64::from(value.0) / 65536.0
}

pub fn fixed(value: f64) -> Fixed {
    Fixed((value * 65536.0).clamp(f64::from(i32::MIN), f64::from(i32::MAX)) as i32)
}

impl Place {
    pub const fn new(x: f64, z: f64) -> Self {
        Self { x, z }
    }

    pub fn square(self, other: Self) -> f64 {
        (self.x - other.x) * (self.x - other.x) + (self.z - other.z) * (self.z - other.z)
    }

    pub fn distance(self, other: Self) -> f64 {
        self.square(other).sqrt()
    }

    /// The place this far away in a direction; 0 is towards +z, like all angles of the simulation.
    pub fn ahead(self, angle: Fixed, distance: f64) -> Self {
        let (sin, cos) = sin_cos(angle);
        Self { x: self.x + distance * number(sin), z: self.z + distance * number(cos) }
    }

    pub fn exact(self) -> Vec2 {
        Vec2::new(fixed(self.x), fixed(self.z))
    }
}

impl From<Vec2> for Place {
    fn from(v: Vec2) -> Self {
        Self { x: number(v.x), z: number(v.z) }
    }
}
