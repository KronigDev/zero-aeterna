//! Sets of tiles of the whole map, which answer a question for many tiles at once.
use crate::vector::{Vec2, vec2};

/// One bit per tile, row by row.
#[derive(Clone)]
pub(crate) struct Mask {
    side: usize,
    words: usize,
    bits: Vec<u64>,
}

impl Mask {
    pub fn empty(side: usize) -> Self {
        let words = side.div_ceil(64);
        Self {
            side,
            words,
            bits: vec![0; words * side],
        }
    }

    pub fn full(side: usize) -> Self {
        let mut mask = Self::empty(side);
        mask.bits.fill(!0);
        mask.cut();
        mask
    }

    /// From one bit per tile in the same order.
    pub fn from_bits(side: usize, bits: impl Iterator<Item = u64>) -> Self {
        let mut mask = Self {
            side,
            words: side.div_ceil(64),
            bits: bits.collect(),
        };
        mask.cut();
        mask
    }

    pub fn from_points(side: usize, points: &[Vec2]) -> Self {
        let mut mask = Self::empty(side);
        for point in points {
            mask.bits[point.y as usize * mask.words + point.x as usize / 64] |= 1 << (point.x as usize % 64);
        }
        mask
    }

    /// Clears the bits behind the end of every row.
    fn cut(&mut self) {
        let last = !0 >> ((64 - self.side % 64) % 64);
        self.bits.chunks_exact_mut(self.words).for_each(|row| row[self.words - 1] &= last);
    }

    fn has(&self, x: usize, y: usize) -> bool {
        self.bits[y * self.words + x / 64] >> (x % 64) & 1 != 0
    }

    pub fn keep(&mut self, other: &Self) {
        self.bits.iter_mut().zip(&other.bits).for_each(|(a, b)| *a &= b);
    }

    pub fn remove(&mut self, other: &Self) {
        self.bits.iter_mut().zip(&other.bits).for_each(|(a, b)| *a &= !b);
    }

    pub fn add(&mut self, other: &Self) {
        self.bits.iter_mut().zip(&other.bits).for_each(|(a, b)| *a |= b);
    }

    /// Asks for every tile that is left whether it stays.
    pub fn retain(&mut self, stays: impl Fn(Vec2) -> bool) {
        for (i, word) in self.bits.iter_mut().enumerate() {
            let mut rest = *word;
            while rest != 0 {
                let bit = rest.trailing_zeros() as usize;
                rest &= rest - 1;
                if !stays(vec2(i % self.words * 64 + bit, i / self.words)) {
                    *word &= !(1 << bit);
                }
            }
        }
    }

    /// Column by column like all areas.
    pub fn points(&self) -> Vec<Vec2> {
        let columns = (0..self.side).flat_map(|x| (0..self.side).map(move |y| (x, y)));
        columns.filter(|(x, y)| self.has(*x, *y)).map(|(x, y)| vec2(x, y)).collect()
    }

    /// All tiles that are at most this far away from one of the mask.
    pub fn grown(&self, radius: f64) -> Self {
        let mut grown = Self::empty(self.side);
        if radius < 0.0 {
            return grown;
        }
        let rows = radius.min(self.side as f64).floor() as usize;
        // From the farthest rows, which are only just touched, to the own one.
        let reaches: Vec<usize> = (0..=rows)
            .rev()
            .map(|dy| (radius * radius - (dy * dy) as f64).max(0.0).sqrt().min(self.side as f64) as usize)
            .collect();
        for (y, row) in self
            .bits
            .chunks_exact(self.words)
            .enumerate()
            .filter(|(_, row)| row.iter().any(|w| *w != 0))
        {
            let (mut wide, mut reach) = (row.to_vec(), 0);
            for (dy, wanted) in (0..=rows).rev().zip(&reaches) {
                while reach < *wanted {
                    // A larger step would leave gaps at both ends of the row, where a part of what is there already is cut off.
                    let step = (wanted - reach).min(reach + 1).min(63);
                    widen(&mut wide, step);
                    reach += step;
                }
                for target in [y.checked_sub(dy), (y + dy < self.side).then_some(y + dy)].into_iter().flatten() {
                    grown.bits[target * self.words..][..self.words]
                        .iter_mut()
                        .zip(&wide)
                        .for_each(|(a, b)| *a |= b);
                }
            }
        }
        grown.cut();
        grown
    }
}

/// Adds the row moved by some tiles in both directions, at most 63.
fn widen(row: &mut [u64], by: usize) {
    let mut before = 0;
    for i in 0..row.len() {
        let own = row[i];
        let after = row.get(i + 1).copied().unwrap_or(0);
        row[i] = own | own << by | before >> (64 - by) | own >> by | after << (64 - by);
        before = own;
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn grows_like_a_circle() {
        let places = [vec2(0, 0), vec2(63, 40), vec2(64, 41), vec2(99, 99), vec2(20, 70)];
        let mask = Mask::from_points(100, &places);
        for radius in [-1.0, 0.0, 1.0, 1.5, 7.3, 25.0, 80.0, 300.0] {
            let grown = mask.grown(radius);
            for (x, y) in (0..100).flat_map(|x| (0..100).map(move |y| (x, y))) {
                let near = places.iter().any(|p| p.distance_to(vec2(x, y)) <= radius);
                assert_eq!(grown.has(x, y), near, "{x} {y} with {radius}");
            }
        }
    }

    #[test]
    fn reaches_from_the_last_column() {
        let grown = Mask::from_points(320, &[vec2(319, 48)]).grown(10.0);
        assert!(grown.has(317, 57) && grown.has(315, 57) && !grown.has(314, 57));
    }

    #[test]
    fn keeps_what_is_wanted() {
        let mut mask = Mask::full(70);
        assert_eq!(mask.points().len(), 4900);
        mask.retain(|at| at.x > at.y);
        mask.remove(&Mask::from_points(70, &[vec2(69, 0)]));
        assert_eq!(mask.points().len(), 70 * 69 / 2 - 1);
        assert_eq!(mask.points()[..3], [vec2(1, 0), vec2(2, 0), vec2(2, 1)]);
    }
}
