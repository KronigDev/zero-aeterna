//! Random numbers that are the same on every machine.
use crate::fixed::Fixed;

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Random(u64);

impl Random {
    pub fn new(seed: u64) -> Self {
        Self(seed)
    }

    /// SplitMix64.
    pub fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        z ^ (z >> 31)
    }

    /// From zero up to but not including one.
    pub fn share(&mut self) -> Fixed {
        Fixed((self.next() >> 48) as i32)
    }

    pub fn between(&mut self, from: Fixed, to: Fixed) -> Fixed {
        from + (to - from) * self.share()
    }

    /// Whole number from `from` to `to`, both included.
    pub fn whole(&mut self, from: u32, to: u32) -> u32 {
        from + (self.next() % (u64::from(to.saturating_sub(from)) + 1)) as u32
    }

    /// From zero up to but not including one, for sums where no more than plus, minus, times and divided is used.
    pub fn fraction(&mut self) -> f64 {
        (self.next() >> 11) as f64 / (1u64 << 53) as f64
    }

    pub fn from_to(&mut self, from: f64, to: f64) -> f64 {
        from + (to - from) * self.fraction()
    }

    pub fn pick<'a, T>(&mut self, list: &'a [T]) -> Option<&'a T> {
        list.get(self.whole(0, (list.len() as u32).saturating_sub(1)) as usize)
    }

    pub fn shuffle<T>(&mut self, list: &mut [T]) {
        for last in (1..list.len()).rev() {
            list.swap(last, self.whole(0, last as u32) as usize);
        }
    }

    pub fn chance(&mut self, chance: Fixed) -> bool {
        self.share() < chance
    }

    /// Bell curve around zero with a standard deviation of one.
    pub fn normal(&mut self) -> Fixed {
        let sum: i32 = (0..3).map(|_| self.next()).map(|n| (0..4).map(|i| ((n >> (i * 16)) & 0xffff) as i32).sum::<i32>()).sum();
        Fixed(sum - (6 << 16))
    }

    pub fn state(&self) -> u64 {
        self.0
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn is_spread_evenly() {
        let mut random = Random::new(7);
        let count = 20_000;
        let mean = (0..count).map(|_| random.share().to_f32()).sum::<f32>() / count as f32;
        assert!((mean - 0.5).abs() < 0.01, "{mean}");
        let values: Vec<f32> = (0..count).map(|_| random.normal().to_f32()).collect();
        let mean = values.iter().sum::<f32>() / count as f32;
        let spread = (values.iter().map(|v| (v - mean).powi(2)).sum::<f32>() / count as f32).sqrt();
        assert!(mean.abs() < 0.03 && (spread - 1.0).abs() < 0.03, "{mean} {spread}");
        assert!((0..100).all(|_| (3..=5).contains(&random.whole(3, 5))));
    }
}
