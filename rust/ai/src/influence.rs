//! Maps with a small number for every tile, on which good places for buildings are found.
use sim::bits::Bits;

/// One number from 0 to 255 for every tile of the territory.
pub struct Influence {
    width: i32,
    pub values: Vec<u8>,
}

impl Influence {
    pub fn new(width: i32) -> Self {
        Self { width, values: vec![0; (width * width) as usize] }
    }

    pub fn set(&mut self, tile: usize, value: f64) {
        self.values[tile] = value.clamp(0.0, 255.0) as u8;
    }

    /// Change the tiles around one: the closer the more, up to `strength`.
    pub fn add(&mut self, (x, z): (i32, i32), reach: f64, strength: f64) {
        let last = f64::from(self.width - 1);
        let range = |middle: i32| (f64::from(middle) - reach).max(0.0) as i32..(f64::from(middle) + reach).min(last) as i32;
        for tz in range(z) {
            for tx in range(x) {
                let away = f64::from((tx - x) * (tx - x) + (tz - z) * (tz - z));
                if away < reach * reach {
                    let tile = (tz * self.width + tx) as usize;
                    self.set(tile, f64::from(self.values[tile]) + strength / reach * (reach - away.sqrt()));
                }
            }
        }
    }
}

/// Where the middle of a building can be, in a part of the map.
pub struct Room {
    blocked: Bits,
    /// Cell at which the part begins.
    start: (i32, i32),
    margin: i32,
}

impl Room {
    /// `blocked` are cells where no part of the building may be; it needs this much room in every direction.
    pub fn new(mut blocked: Bits, start: (i32, i32), radius: i32) -> Self {
        spread(&mut blocked, radius);
        Self { blocked, start, margin: radius }
    }

    /// A free cell in a tile that is `ratio` cells wide.
    pub fn in_tile(&self, tile: (i32, i32), ratio: i32) -> Option<(i32, i32)> {
        let end = self.blocked.size() - self.margin;
        let range = |tile: i32, start: i32| (tile * ratio).max(self.margin) - start..((tile + 1) * ratio - start).min(end);
        let (x0, z0) = self.start;
        let (mut columns, rows) = (range(tile.0, x0), range(tile.1, z0));
        if rows.clone().all(|z| self.blocked.is_filled(z, columns.start, columns.end)) {
            return None;
        }
        columns.find_map(|x| rows.clone().find(|z| !self.blocked.get(x, *z)).map(|z| (x + x0, z + z0)))
    }
}

/// Block everything that is less than a radius away from a blocked cell.
fn spread(blocked: &mut Bits, radius: i32) {
    let half_width = |away: i32| if away == 0 { radius } else { (f64::from(radius * radius) - (f64::from(away) - 0.5) * (f64::from(away) - 0.5)).max(0.0).sqrt().round() as i32 };
    let mut row = blocked.clone();
    let mut reach = 0;
    for away in (0..=radius).rev() {
        row.widen(half_width(away) - reach);
        reach = half_width(away);
        blocked.merge_shifted(&row, away);
        blocked.merge_shifted(&row, -away);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn room_is_round() {
        let mut blocked = Bits::new(100);
        blocked.set(50, 50, true);
        let room = Room::new(blocked, (0, 0), 10);
        for (x, z) in (30..70).flat_map(|x| (30..70).map(move |z| (x, z))) {
            let away = f64::from((x - 50) * (x - 50) + (z - 50) * (z - 50)).sqrt();
            if (away - 10.0).abs() > 1.0 {
                assert_eq!(room.blocked.get(x, z), away < 10.0, "{x} {z}");
            }
        }
    }

    #[test]
    fn influence_stays_in_range() {
        let mut map = Influence::new(20);
        map.add((5, 5), 4.0, 200.0);
        map.add((5, 5), 4.0, 200.0);
        assert_eq!(map.values[5 * 20 + 5], 255);
        assert_eq!(map.values[5 * 20 + 8], 100);
        assert_eq!(map.values[5 * 20 + 9], 0);
        map.add((5, 5), 4.0, -400.0);
        assert_eq!(map.values[5 * 20 + 8], 0);
    }
}
