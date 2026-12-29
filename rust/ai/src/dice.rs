//! Random decisions that are the same on every machine and survive saving.
use serde::{Deserialize, Serialize};
use sim::random::Random;

#[derive(Clone, Copy, Debug, Default, Serialize, Deserialize)]
pub struct Dice(pub u64);

impl Dice {
    /// From zero up to but not including one.
    fn share(&mut self) -> f64 {
        let mut random = Random::new(self.0);
        let value = (random.next() >> 11) as f64 / (1u64 << 53) as f64;
        self.0 = random.state();
        value
    }

    pub fn between(&mut self, from: f64, to: f64) -> f64 {
        from + (to - from) * self.share()
    }

    pub fn chance(&mut self, chance: f64) -> bool {
        self.share() < chance
    }

    /// Whole number from zero up to but not including `end`.
    pub fn below(&mut self, end: usize) -> usize {
        ((self.share() * end as f64) as usize).min(end.saturating_sub(1))
    }

    /// Number of one of the first in a list of this length; `part` says how many of them count.
    pub fn among(&mut self, length: usize, part: f64) -> usize {
        (self.share() * length as f64 * part) as usize
    }

    pub fn pick<'a, T>(&mut self, list: &'a [T]) -> Option<&'a T> {
        list.get(self.below(list.len()))
    }
}
