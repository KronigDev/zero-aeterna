//! Random numbers that are the same on every machine.
use crate::vector::Number;
use std::cell::Cell;
use std::f64::consts::PI;

/// Can be used through a shared reference, because every part of a script needs it.
#[derive(Debug)]
pub struct Random(Cell<u64>);

impl Random {
    pub fn new(seed: u32) -> Self {
        Self(Cell::new(u64::from(seed)))
    }

    /// Counts for as long as the counter is below another random number every time, which makes high counts rare.
    pub fn counts(&self, min: impl Number, max: impl Number) -> impl Iterator<Item = usize> {
        let (min, max) = (min.number(), max.number());
        (0..).take_while(move |i| (*i as f64) < self.whole(min, max))
    }

    /// From zero up to but not including one (SplitMix64).
    pub fn share(&self) -> f64 {
        let state = self.0.get().wrapping_add(0x9e37_79b9_7f4a_7c15);
        self.0.set(state);
        let mut z = state;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        ((z ^ (z >> 31)) >> 11) as f64 / (1u64 << 53) as f64
    }

    /// From `min` up to but not including `max`.
    pub fn float(&self, min: impl Number, max: impl Number) -> f64 {
        let (min, max) = (min.number(), max.number());
        min + self.share() * (max - min)
    }

    /// Whole number from `min` to `max`, both included. Limits in between make the last number less likely.
    pub fn whole(&self, min: impl Number, max: impl Number) -> f64 {
        self.below(min, max.number() + 1.0)
    }

    /// Whole number from `min` up to but not including `max`.
    pub fn below(&self, min: impl Number, max: impl Number) -> f64 {
        self.float(min, max).floor()
    }

    pub fn chance(&self, chance: f64) -> bool {
        self.share() < chance
    }

    /// Either way with the same chance.
    pub fn coin(&self) -> bool {
        self.chance(0.5)
    }

    pub fn angle(&self) -> f64 {
        self.float(0.0, 2.0 * PI)
    }

    pub fn pick<'a, T>(&self, choices: &'a [T]) -> &'a T {
        &choices[(choices.len() as f64 * self.share()) as usize]
    }

    /// The same things in any order.
    pub fn shuffled<T: Clone>(&self, things: &[T]) -> Vec<T> {
        let mut result = Vec::with_capacity(things.len());
        for (i, thing) in things.iter().enumerate() {
            result.push(thing.clone());
            if i > 0 {
                result.swap(i, self.whole(0, i) as usize);
            }
        }
        result
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn stays_inside_the_limits() {
        let random = Random::new(5);
        let numbers: Vec<f64> = (0..1000).map(|_| random.whole(2, 4)).collect();
        assert!([2.0, 3.0, 4.0].iter().all(|n| numbers.contains(n)) && numbers.iter().all(|n| (2.0..=4.0).contains(n)));
        assert!((0..1000).all(|_| (1.0..2.0).contains(&random.float(1, 2))));
        let mut shuffled = random.shuffled(&[1, 2, 3, 4, 5]);
        shuffled.sort_unstable();
        assert_eq!(shuffled, [1, 2, 3, 4, 5]);
    }
}
