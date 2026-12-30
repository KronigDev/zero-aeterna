//! The rating of players, calculated like in the lobby of the original.

pub const FIRST: i32 = 1200;
/// Beyond these bounds the formula makes no sense any more, and nobody gets there by playing.
const LOWEST: i32 = 100;
const HIGHEST: i32 = 4000;
const MOST_AT_ONCE: i32 = 200;
/// Differences that are larger do not count more.
const ELO_SURE_WIN: f64 = 600.0;
/// From here on the rating moves with full weight.
const ELO_K_FACTOR_RATING: f64 = 2200.0;
const ANTI_INFLATION: f64 = 0.015;
const VOLATILITY: f64 = 50.0;
const GAMES_UNTIL_STEADY: f64 = 20.0;

/// By how much the rating of a player changes. `result` is 1 for a victory and -1 for a defeat.
pub fn change(own: i32, other: i32, played: u32, result: i32) -> i32 {
    let (own, other) = (own.clamp(LOWEST, HIGHEST), other.clamp(LOWEST, HIGHEST));
    let change = original(own, other, played, result).clamp(-MOST_AT_ONCE, MOST_AT_ONCE);
    (own + change).clamp(LOWEST, HIGHEST) - own
}

fn original(own: i32, other: i32, played: u32, result: i32) -> i32 {
    let (own, other, played, result) = (f64::from(own), f64::from(other), f64::from(played), f64::from(result));
    let weight = VOLATILITY * (own.min(ELO_K_FACTOR_RATING) / ELO_K_FACTOR_RATING + 1.0) / 2.0;
    let volatility = weight * ((played.clamp(0.0, GAMES_UNTIL_STEADY) / GAMES_UNTIL_STEADY + 0.25) / 1.25);
    // Whoever surely wins gets nothing for it, but nobody loses points by winning.
    let difference = other - own;
    let adjustment = (difference + result * ELO_SURE_WIN) / volatility - ANTI_INFLATION;
    (if result > 0.0 { adjustment.max(0.0) } else { adjustment.min(0.0) }).round_ties_even() as i32
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Computed with the program of the original server.
    const KNOWN: [(i32, i32, u32, i32, i32); 32] = [
        (1200, 1200, 0, 1, 78), (1200, 1200, 0, -1, -78), (1200, 1900, 3, 1, 105), (1900, 1200, 30, 1, 0), (2300, 1600, 25, -1, -26), (900, 1450, 8, -1, -3),
        (1726, 1017, 25, 1, 0), (696, 2594, 6, -1, 0), (637, 2478, 13, 1, 105), (752, 2176, 26, 1, 60), (1385, 771, 35, -1, -30), (642, 907, 14, 1, 35),
        (2024, 603, 14, 1, 0), (945, 1586, 26, 1, 35), (882, 1663, 35, 1, 39), (822, 1169, 23, 1, 28), (657, 644, 39, 1, 18), (2433, 2577, 27, -1, -9),
        (2307, 2256, 23, -1, -13), (1417, 1136, 15, 1, 10), (1629, 2551, 31, -1, 0), (2238, 1579, 38, 1, 0), (883, 2496, 26, 1, 63), (1801, 1022, 31, -1, -30),
        (560, 717, 35, -1, -14), (1793, 1834, 38, -1, -12), (2268, 681, 5, -1, -109), (2341, 666, 3, -1, -142), (2225, 1565, 24, -1, -25), (492, 2291, 22, 1, 78),
        (879, 2422, 3, 1, 191), (1577, 929, 15, -1, -36),
    ];

    #[test]
    fn ratings_move_like_in_the_original() {
        for (own, other, played, result, expected) in KNOWN {
            assert_eq!(change(own, other, played, result), expected, "{own} against {other} after {played} games, result {result}");
        }
    }

    #[test]
    fn nobody_gets_an_absurd_rating() {
        let (mut one, mut other) = (FIRST, FIRST);
        for played in 0..5000 {
            one += change(one, other, played, 1);
            other += change(other, one, played, -1);
        }
        assert!(other >= LOWEST && one < 2500, "{one} {other}");
        for own in (-3000..6000).step_by(50) {
            for played in [0, 5, 30] {
                assert!(change(own, 1200, played, 1) >= 0 && change(own, 1200, played, -1) <= 0 && change(own, 1200, played, 1) <= MOST_AT_ONCE);
            }
        }
    }
}
