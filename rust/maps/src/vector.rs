//! Numbers and places on the map. Everything a map script calculates with is a 64-bit float.
use std::ops::{Add, AddAssign, Mul, Neg, Sub};

/// Whatever can be given where a number is needed, so that scripts can write `1` as well as `1.0`.
pub trait Number: Copy {
    fn number(self) -> f64;
}

macro_rules! numbers {
    ($($kind:ty)*) => {
        $(impl Number for $kind {
            fn number(self) -> f64 {
                self as f64
            }
        })*
    };
}
numbers!(f64 f32 i32 u32 u16 usize);

/// To the nearest whole number; halves go up.
pub fn round(value: f64) -> f64 {
    let floor = value.floor();
    if value - floor >= 0.5 { floor + 1.0 } else { floor }
}

/// Counts from zero for as long as the counter is below the limit.
pub fn times(limit: impl Number) -> std::ops::Range<usize> {
    0..limit.number().ceil().max(0.0) as usize
}

/// A place on the map, measured in tiles.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Vec2 {
    pub x: f64,
    pub y: f64,
}

pub fn vec2(x: impl Number, y: impl Number) -> Vec2 {
    Vec2 {
        x: x.number(),
        y: y.number(),
    }
}

impl Add for Vec2 {
    type Output = Self;
    fn add(self, other: Self) -> Self {
        vec2(self.x + other.x, self.y + other.y)
    }
}

impl AddAssign for Vec2 {
    fn add_assign(&mut self, other: Self) {
        *self = *self + other;
    }
}

impl Sub for Vec2 {
    type Output = Self;
    fn sub(self, other: Self) -> Self {
        vec2(self.x - other.x, self.y - other.y)
    }
}

impl Mul<f64> for Vec2 {
    type Output = Self;
    fn mul(self, factor: f64) -> Self {
        vec2(self.x * factor, self.y * factor)
    }
}

impl std::ops::Div<f64> for Vec2 {
    type Output = Self;
    fn div(self, divisor: f64) -> Self {
        vec2(self.x / divisor, self.y / divisor)
    }
}

impl Neg for Vec2 {
    type Output = Self;
    fn neg(self) -> Self {
        vec2(-self.x, -self.y)
    }
}

impl std::iter::Sum for Vec2 {
    fn sum<I: Iterator<Item = Self>>(places: I) -> Self {
        places.fold(Self::default(), Add::add)
    }
}

impl Vec2 {
    /// The middle of all given places.
    pub fn average(places: &[Self]) -> Self {
        places.iter().copied().sum::<Self>() / places.len() as f64
    }

    pub fn dot(self, other: Self) -> f64 {
        self.x * other.x + self.y * other.y
    }

    pub fn cross(self, other: Self) -> f64 {
        self.x * other.y - self.y * other.x
    }

    pub fn length_squared(self) -> f64 {
        self.dot(self)
    }

    pub fn length(self) -> f64 {
        self.length_squared().sqrt()
    }

    pub fn normalize(self) -> Self {
        let length = self.length();
        if length == 0.0 { self } else { self / length }
    }

    /// Turned clockwise as seen with y pointing up.
    pub fn rotate(self, angle: f64) -> Self {
        let (sin, cos) = (libm::sin(angle), libm::cos(angle));
        vec2(self.x * cos + self.y * sin, -self.x * sin + self.y * cos)
    }

    pub fn rotate_around(self, angle: f64, center: Self) -> Self {
        (self - center).rotate(angle) + center
    }

    pub fn round(self) -> Self {
        vec2(round(self.x), round(self.y))
    }

    pub fn floor(self) -> Self {
        vec2(self.x.floor(), self.y.floor())
    }

    pub fn ceil(self) -> Self {
        vec2(self.x.ceil(), self.y.ceil())
    }

    pub fn perpendicular(self) -> Self {
        vec2(-self.y, self.x)
    }

    pub fn distance_to_squared(self, other: Self) -> f64 {
        (other - self).length_squared()
    }

    pub fn distance_to(self, other: Self) -> f64 {
        (other - self).length()
    }

    /// Direction towards another place: north is zero, east a quarter turn.
    pub fn angle_to(self, other: Self) -> f64 {
        libm::atan2(other.x - self.x, other.y - self.y)
    }

    pub fn min(self, other: Self) -> Self {
        vec2(self.x.min(other.x), self.y.min(other.y))
    }

    pub fn max(self, other: Self) -> Self {
        vec2(self.x.max(other.x), self.y.max(other.y))
    }
}

pub fn disk_area(radius: impl Number) -> f64 {
    std::f64::consts::PI * (radius.number() * radius.number())
}

/// Direction from one place to another, counterclockwise from the x axis.
pub fn direction(from: Vec2, to: Vec2) -> f64 {
    libm::atan2(to.y - from.y, to.x - from.x)
}

/// A place at the given distance and angle (counterclockwise from the x axis) from the center.
pub fn around(center: Vec2, distance: impl Number, angle: f64) -> Vec2 {
    center + vec2(distance, 0).rotate(-angle)
}

/// Places with equal spacing on a circle and the angle of each.
pub fn points_on_circle(count: impl Number, start: f64, radius: impl Number, center: Vec2) -> (Vec<Vec2>, Vec<f64>) {
    let count = count.number();
    points_on_arc(count, 2.0 * std::f64::consts::PI * (count - 1.0) / count, start, radius, center)
}

/// Places with equal spacing on a part of a circle, both ends included, and the angle of each.
pub fn points_on_arc(count: impl Number, length: f64, start: f64, radius: impl Number, center: Vec2) -> (Vec<Vec2>, Vec<f64>) {
    let count = round(count.number());
    times(count)
        .map(|i| start + length * i as f64 / (count - 1.0).max(1.0))
        .map(|angle| (center + vec2(radius, 0).rotate(-angle), angle))
        .unzip()
}

/// Distance of a point from the line through two others; the sign tells the side.
pub fn distance_from_line(start: Vec2, end: Vec2, point: Vec2) -> f64 {
    (start - end).normalize().cross(point - end)
}

/// Whether two lines of the given width touch each other.
pub fn lines_touch(start1: Vec2, end1: Vec2, start2: Vec2, end2: Vec2, width: f64) -> bool {
    let (line1, line2, starts) = (start1 - end1, start2 - end2, start1 - start2);
    distance_from_line(start1, end1, start2).abs() < width
        || distance_from_line(start1, end1, end2).abs() < width
        || distance_from_line(start2, end2, start1).abs() < width
        || distance_from_line(start2, end2, end1).abs() < width
        || line1.cross(starts) * line1.cross(start1 - end2) <= 0.0 && line2.cross(starts) * line2.cross(start2 - end1) >= 0.0
}

/// Smallest and largest coordinates of the places.
pub fn bounding_box(points: &[Vec2]) -> (Vec2, Vec2) {
    points
        .iter()
        .fold((points[0], points[0]), |(min, max), p| (min.min(*p), max.max(*p)))
}

/// All whole tiles from one corner to the other.
pub fn tiles_between((min, max): (Vec2, Vec2)) -> impl Iterator<Item = Vec2> {
    let count = |length: f64| times(length.floor() + 1.0);
    count(max.x - min.x).flat_map(move |x| count(max.y - min.y).map(move |y| min + vec2(x, y)))
}

/// Order of the places on a short round trip through all of them.
pub fn shortest_round_trip(points: &[Vec2]) -> Vec<usize> {
    if points.len() <= 3 {
        return (0..points.len()).collect();
    }
    let mut order = vec![0, 1, 2];
    let distance = |a: usize, b: usize| points[a].distance_to(points[b]);
    let mut lengths = vec![distance(1, 0), distance(2, 1), distance(0, 2)];
    for added in 3..points.len() {
        let mut best = (f64::INFINITY, 0, [0.0; 2]);
        for (k, length) in lengths.iter().enumerate() {
            let ways = [distance(added, order[k]), distance(added, order[(k + 1) % order.len()])];
            let longer = ways[0] + ways[1] - length;
            if longer < best.0 {
                best = (longer, k, ways);
            }
        }
        let (_, k, ways) = best;
        order.insert(k + 1, added);
        lengths.splice(k..=k, ways);
    }
    order
}

/// A smooth curve through four equally spaced values, read at `x` after the second one.
pub fn cubic(tension: f64, x: f64, [p0, p1, p2, p3]: [f64; 4]) -> f64 {
    let p = -tension * p0 + (2.0 - tension) * p1 + (tension - 2.0) * p2 + tension * p3;
    let q = 2.0 * tension * p0 + (tension - 3.0) * p1 + (3.0 - 2.0 * tension) * p2 - tension * p3;
    let r = -tension * p0 + tension * p2;
    ((p * x + q) * x + r) * x + p1
}

/// A smooth surface through four by four values, read at a place after the second row and column.
pub fn bicubic(at: Vec2, values: [[f64; 4]; 4]) -> f64 {
    cubic(0.5, at.x, values.map(|row| cubic(0.5, at.y, row)))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rounds_halves_up() {
        assert_eq!((round(0.5), round(-0.5), round(-1.5), round(2.4)), (1.0, 0.0, -1.0, 2.0));
        assert_eq!((times(2.5).len(), times(3).len(), times(-1).len()), (3, 3, 0));
    }

    #[test]
    fn round_trip_visits_the_corners_in_order() {
        let square = [vec2(0, 0), vec2(10, 10), vec2(10, 0), vec2(0, 10)];
        let order = shortest_round_trip(&square);
        let length: f64 = (0..4).map(|i| square[order[i]].distance_to(square[order[(i + 1) % 4]])).sum();
        assert_eq!(length, 40.0);
    }

    #[test]
    fn curves_pass_through_their_points() {
        assert_eq!(cubic(1.0, 0.0, [1.0, 2.0, 5.0, 3.0]), 2.0);
        assert_eq!(cubic(1.0, 1.0, [1.0, 2.0, 5.0, 3.0]), 5.0);
    }
}
