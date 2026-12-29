//! 16.16 fixed-point arithmetic with the same rounding as the original game.
use std::ops::{Add, AddAssign, Div, Mul, Neg, Sub, SubAssign};

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct Fixed(pub i32);

// Written as an ordinary number; every fixed number fits into it exactly.
impl serde::Serialize for Fixed {
    fn serialize<S: serde::Serializer>(&self, serializer: S) -> Result<S::Ok, S::Error> {
        if serializer.is_human_readable() { serializer.serialize_f64(f64::from(self.0) / 65536.0) } else { serializer.serialize_i32(self.0) }
    }
}
impl<'de> serde::Deserialize<'de> for Fixed {
    fn deserialize<D: serde::Deserializer<'de>>(deserializer: D) -> Result<Self, D::Error> {
        if deserializer.is_human_readable() { f64::deserialize(deserializer).map(|n| Self((n * 65536.0).round() as i32)) } else { i32::deserialize(deserializer).map(Self) }
    }
}

impl Fixed {
    pub const ZERO: Self = Self(0);
    pub const ONE: Self = Self(1 << 16);

    pub const fn int(n: i32) -> Self {
        Self(n << 16)
    }

    pub const fn fraction(n: i32, d: i32) -> Self {
        Self((n << 16) / d)
    }

    pub const fn floor(self) -> i32 {
        self.0 >> 16
    }

    pub const fn round(self) -> i32 {
        (self.0 + (1 << 15)) >> 16
    }

    pub fn from_f64(value: f64) -> Self {
        Self((value * f64::from(Self::ONE.0)).round() as i32)
    }

    pub fn to_f64(self) -> f64 {
        f64::from(self.0) / f64::from(Self::ONE.0)
    }

    pub fn to_f32(self) -> f32 {
        self.0 as f32 / 65536.0
    }

    /// `self * n / d` without intermediate rounding or overflow.
    pub fn mul_div(self, n: Self, d: Self) -> Self {
        Self((self.0 as i64 * n.0 as i64 / d.0 as i64) as i32)
    }
}

impl Add for Fixed {
    type Output = Self;
    fn add(self, o: Self) -> Self {
        Self(self.0 + o.0)
    }
}
impl Sub for Fixed {
    type Output = Self;
    fn sub(self, o: Self) -> Self {
        Self(self.0 - o.0)
    }
}
impl Neg for Fixed {
    type Output = Self;
    fn neg(self) -> Self {
        Self(-self.0)
    }
}
impl Mul for Fixed {
    type Output = Self;
    fn mul(self, o: Self) -> Self {
        Self(((self.0 as i64 * o.0 as i64) >> 16) as i32)
    }
}
impl Div for Fixed {
    type Output = Self;
    fn div(self, o: Self) -> Self {
        Self((((self.0 as i64) << 16) / o.0 as i64) as i32)
    }
}
impl Mul<i32> for Fixed {
    type Output = Self;
    fn mul(self, n: i32) -> Self {
        Self(self.0 * n)
    }
}
impl Div<i32> for Fixed {
    type Output = Self;
    fn div(self, n: i32) -> Self {
        Self(self.0 / n)
    }
}
impl AddAssign for Fixed {
    fn add_assign(&mut self, o: Self) {
        *self = *self + o;
    }
}
impl SubAssign for Fixed {
    fn sub_assign(&mut self, o: Self) {
        *self = *self - o;
    }
}

/// Angles in radians; 0 points along +z and positive angles turn towards +x, like in the original game.
pub const PI: Fixed = Fixed(205_887);
const TURN: i64 = 6746518852;
/// atan(2^-i) with 30 binary digits after the point.
const ATAN: [i64; 26] = [843314857, 497837829, 263043837, 133525159, 67021687, 33543516, 16775851, 8388437, 4194283, 2097149, 1048576, 524288, 262144, 131072, 65536, 32768, 16384, 8192, 4096, 2048, 1024, 512, 256, 128, 64, 32];
const GAIN: i64 = 652032874;

/// Sine and cosine, calculated only with whole numbers so that every machine gets the same result.
pub fn sin_cos(angle: Fixed) -> (Fixed, Fixed) {
    let mut rest = ((angle.0 as i64) << 14) % TURN;
    if rest > TURN / 2 {
        rest -= TURN;
    } else if rest < -TURN / 2 {
        rest += TURN;
    }
    // The rotation below only reaches a quarter turn to each side.
    let mirrored = rest.abs() > TURN / 4;
    if mirrored {
        rest -= rest.signum() * TURN / 2;
    }
    let (mut x, mut y) = (GAIN, 0i64);
    for (i, step) in ATAN.iter().enumerate() {
        let sign = if rest >= 0 { 1 } else { -1 };
        (x, y) = (x - sign * (y >> i), y + sign * (x >> i));
        rest -= sign * step;
    }
    let round = |v: i64| Fixed(((if mirrored { -v } else { v } + (1 << 13)) >> 14) as i32);
    (round(y), round(x))
}

/// `base` to the power of `exponent` for whole numbers from 1 up, calculated only with whole numbers.
pub fn power(base: u32, exponent: Fixed) -> Fixed {
    const DIGITS: u32 = 40;
    let one = 1u128 << DIGITS;
    // Logarithm to the base 2 with 40 binary digits, one digit at a time by squaring.
    let whole = base.max(1).ilog2();
    let mut rest = (u128::from(base.max(1)) << DIGITS) >> whole;
    let mut logarithm = u128::from(whole) << DIGITS;
    for digit in (0..DIGITS).rev() {
        rest = (rest * rest) >> DIGITS;
        if rest >= one * 2 {
            rest >>= 1;
            logarithm |= 1 << digit;
        }
    }
    let product = (logarithm * exponent.0.max(0) as u128) >> 16;
    // 2 to the power of the part after the point, from the roots of 2.
    let (mut value, mut root) = (one, one * 2);
    for digit in (0..DIGITS).rev() {
        root = (root << DIGITS).isqrt();
        if product >> digit & 1 == 1 {
            value = (value * root) >> DIGITS;
        }
    }
    Fixed((((value << (product >> DIGITS)) + (1 << (DIGITS - 17))) >> (DIGITS - 16)) as i32)
}

/// Like [`Fixed`], but for sums that do not fit into it, such as the treasury of a rich player.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, PartialOrd, Ord)]
pub struct Long(pub i64);

impl serde::Serialize for Long {
    fn serialize<S: serde::Serializer>(&self, serializer: S) -> Result<S::Ok, S::Error> {
        if serializer.is_human_readable() { serializer.serialize_f64(self.0 as f64 / 65536.0) } else { serializer.serialize_i64(self.0) }
    }
}
impl<'de> serde::Deserialize<'de> for Long {
    fn deserialize<D: serde::Deserializer<'de>>(deserializer: D) -> Result<Self, D::Error> {
        if deserializer.is_human_readable() { f64::deserialize(deserializer).map(|n| Self((n * 65536.0).round() as i64)) } else { i64::deserialize(deserializer).map(Self) }
    }
}

impl Long {
    pub const ZERO: Self = Self(0);

    pub const fn int(n: i64) -> Self {
        Self(n << 16)
    }

    pub const fn floor(self) -> i64 {
        self.0 >> 16
    }

    pub fn to_f64(self) -> f64 {
        self.0 as f64 / 65536.0
    }
}

impl From<Fixed> for Long {
    fn from(value: Fixed) -> Self {
        Self(i64::from(value.0))
    }
}
impl PartialEq<Fixed> for Long {
    fn eq(&self, other: &Fixed) -> bool {
        self.0 == i64::from(other.0)
    }
}
impl PartialOrd<Fixed> for Long {
    fn partial_cmp(&self, other: &Fixed) -> Option<std::cmp::Ordering> {
        self.0.partial_cmp(&i64::from(other.0))
    }
}
impl AddAssign<Fixed> for Long {
    fn add_assign(&mut self, other: Fixed) {
        self.0 += i64::from(other.0);
    }
}
impl SubAssign<Fixed> for Long {
    fn sub_assign(&mut self, other: Fixed) {
        self.0 -= i64::from(other.0);
    }
}
impl Mul<i32> for Long {
    type Output = Self;
    fn mul(self, other: i32) -> Self {
        Self(self.0 * i64::from(other))
    }
}
impl SubAssign for Long {
    fn sub_assign(&mut self, other: Self) {
        self.0 -= other.0;
    }
}
impl AddAssign for Long {
    fn add_assign(&mut self, other: Self) {
        self.0 += other.0;
    }
}

/// Position or direction on the ground plane.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash, serde::Serialize, serde::Deserialize)]
pub struct Vec2 {
    pub x: Fixed,
    pub z: Fixed,
}

impl Vec2 {
    pub const ZERO: Self = Self { x: Fixed::ZERO, z: Fixed::ZERO };

    pub const fn new(x: Fixed, z: Fixed) -> Self {
        Self { x, z }
    }

    pub fn length(self) -> Fixed {
        let (x, z) = (self.x.0 as i64, self.z.0 as i64);
        Fixed(((x * x + z * z) as u64).isqrt() as i32)
    }

    /// Direction in which this vector points; zero for the zero vector.
    pub fn angle(self) -> Fixed {
        // Scaled up so that short vectors are as precise as long ones.
        let (mut x, mut y) = (self.z.0 as i64, self.x.0 as i64);
        let shift = (x.unsigned_abs() | y.unsigned_abs()).leading_zeros().saturating_sub(4);
        (x, y) = (x << shift, y << shift);
        let mut angle = 0i64;
        if x < 0 {
            angle = if y >= 0 { TURN / 2 } else { -TURN / 2 };
            (x, y) = (-x, -y);
        }
        for (i, step) in ATAN.iter().enumerate() {
            let sign = if y > 0 { 1 } else if y < 0 { -1 } else { break };
            (x, y) = (x + sign * (y >> i), y - sign * (x >> i));
            angle += sign * step;
        }
        Fixed(((angle + (1 << 13)) >> 14) as i32)
    }

    /// Turned around the origin: the direction of angle 0 becomes the direction of `angle`.
    pub fn rotated(self, angle: Fixed) -> Self {
        let (sin, cos) = sin_cos(angle);
        Self::new(self.x * cos + self.z * sin, self.z * cos - self.x * sin)
    }

    pub fn dot(self, o: Self) -> Fixed {
        Fixed(((self.x.0 as i64 * o.x.0 as i64 + self.z.0 as i64 * o.z.0 as i64) >> 16) as i32)
    }

    /// Square of the length, exact and with 32 binary digits after the point.
    pub fn square(self) -> i64 {
        self.x.0 as i64 * self.x.0 as i64 + self.z.0 as i64 * self.z.0 as i64
    }

    pub fn scaled(self, n: i32, d: i32) -> Self {
        Self::new(self.x * n / d, self.z * n / d)
    }

    /// Same direction with the given length; zero stays zero.
    pub fn with_length(self, length: Fixed) -> Self {
        let current = self.length();
        if current == Fixed::ZERO {
            return Self::ZERO;
        }
        Self::new(self.x.mul_div(length, current), self.z.mul_div(length, current))
    }
}

impl Add for Vec2 {
    type Output = Self;
    fn add(self, o: Self) -> Self {
        Self::new(self.x + o.x, self.z + o.z)
    }
}
impl Mul<i32> for Vec2 {
    type Output = Self;
    fn mul(self, n: i32) -> Self {
        Self::new(self.x * n, self.z * n)
    }
}
impl Sub for Vec2 {
    type Output = Self;
    fn sub(self, o: Self) -> Self {
        Self::new(self.x - o.x, self.z - o.z)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn arithmetic_is_exact() {
        assert_eq!(Fixed::fraction(3, 2) * Fixed::int(4), Fixed::int(6));
        assert_eq!(Fixed::int(1) / Fixed::int(4), Fixed::fraction(1, 4));
        assert_eq!(Fixed::fraction(-1, 2).floor(), -1);
        assert_eq!(Fixed::int(20000).mul_div(Fixed::int(3), Fixed::int(4)), Fixed::int(15000));
    }

    #[test]
    fn powers_are_precise() {
        for base in 1..200u32 {
            for exponent in [0.0, 0.5, 0.7, 0.8, 1.0, 1.5] {
                let (exact, value) = (f64::from(base).powf(exponent), power(base, Fixed((exponent * 65536.0) as i32)));
                assert!((f64::from(value.0) / 65536.0 - exact).abs() < 1e-4 * exact.max(1.0), "{base}^{exponent}");
            }
        }
    }

    #[test]
    fn angles_are_precise() {
        for step in -400..400 {
            let angle = step as f64 * 0.0157;
            let (sin, cos) = sin_cos(Fixed((angle * 65536.0) as i32));
            assert!((sin.0 as f64 / 65536.0 - angle.sin()).abs() < 5e-5 && (cos.0 as f64 / 65536.0 - angle.cos()).abs() < 5e-5, "{angle}");
            for length in [0.01, 1.0, 900.0] {
                let v = Vec2::new(Fixed((angle.sin() * length * 65536.0) as i32), Fixed((angle.cos() * length * 65536.0) as i32));
                let difference = (v.angle().0 as f64 / 65536.0 - angle).rem_euclid(std::f64::consts::TAU);
                assert!(difference.min(std::f64::consts::TAU - difference) < 2e-3 / length.min(1.0) / 100.0 + 5e-5, "{angle} {length}: {difference}");
            }
        }
        assert_eq!(Vec2::ZERO.angle(), Fixed::ZERO);
        let quarter = Vec2::new(Fixed::ZERO, Fixed::int(10)).rotated(PI / 2);
        assert!((quarter.x - Fixed::int(10)).0.abs() < 40 && quarter.z.0.abs() < 40);
    }

    #[test]
    fn vector_length() {
        let v = Vec2::new(Fixed::int(3000), Fixed::int(-4000));
        assert_eq!(v.length(), Fixed::int(5000));
        assert_eq!(v.with_length(Fixed::int(5)), Vec2::new(Fixed::int(3), Fixed::int(-4)));
        assert_eq!(Vec2::ZERO.with_length(Fixed::ONE), Vec2::ZERO);
    }
}
