//! Conversion between decimal text and 16.16 fixed-point numbers, digit for digit like the original game.

/// Reads as much of the text as is a decimal number; anything else ends the number.
pub fn parse(text: &str) -> i32 {
    let (negative, digits) = match text.as_bytes() {
        [b'-', rest @ ..] => (true, rest),
        [b'+', rest @ ..] => (false, rest),
        all => (false, all),
    };
    let whole = digits.iter().take_while(|c| c.is_ascii_digit()).count();
    let mut value = digits[..whole].iter().fold(0i32, |v, c| v.wrapping_mul(10).wrapping_add(i32::from(c - b'0') << 16));
    if digits.get(whole) == Some(&b'.') {
        // Digits after the fifth are too small to matter.
        let (fraction, divisor) = digits[whole + 1..].iter().take_while(|c| c.is_ascii_digit()).take(5).fold((0u64, 1u64), |(f, d), c| (f * 10 + u64::from(c - b'0'), d * 10));
        value = value.wrapping_add(((fraction << 16) / divisor) as i32);
    }
    if negative { value.wrapping_neg() } else { value }
}

/// The shortest decimal text that reads back as the same number.
pub fn format(value: i32) -> String {
    let magnitude = value.unsigned_abs();
    let mut text = format!("{}{}", if value < 0 { "-" } else { "" }, magnitude >> 16);
    let fraction = u64::from(magnitude & 0xffff);
    if fraction == 0 {
        return text;
    }
    text.push('.');
    let (mut digits, mut divisor) = (0u64, 1u64);
    loop {
        digits *= 10;
        divisor *= 10;
        let digit = ((fraction * divisor) >> 16) - digits;
        digits += digit;
        let exact = |n: u64| (n << 16) / divisor == fraction;
        let last = if exact(digits) { Some(digit) } else if digit <= 8 && exact(digits + 1) { Some(digit + 1) } else { None };
        text.push_str(&last.unwrap_or(digit).to_string());
        if last.is_some() {
            return text;
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn reads_decimals() {
        assert_eq!(parse("4.5"), 9 << 15);
        assert_eq!(parse("-1.25"), -(5 << 14));
        assert_eq!(parse("+7"), 7 << 16);
        assert_eq!(parse(".5"), 1 << 15);
        assert_eq!(parse(""), 0);
        assert_eq!(parse("3m"), 3 << 16);
    }

    #[test]
    fn text_round_trip_is_exact() {
        for value in (-200_000..200_000).chain([i32::MAX, i32::MIN + 1]) {
            assert_eq!(parse(&format(value)), value);
        }
        assert_eq!(format(parse("0.1")), "0.1");
        assert_eq!(format(parse("2.75")), "2.75");
    }
}
