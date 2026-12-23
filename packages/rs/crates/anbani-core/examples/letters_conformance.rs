//! Exhaustive stable comparison stream for Anbani's native letter numeral languages.
use anbani_core::numbers::letters::{from_letters, to_letters, Convention, LETTERS_MAX};

fn main() {
    for convention in [Convention::Classic, Convention::ClassicU] {
        for value in 1..=LETTERS_MAX {
            let encoded = to_letters(i64::from(value), convention).expect("valid letter numeral");
            let decoded = from_letters(&encoded).expect("valid letter numeral encoding");
            assert_eq!(decoded, value);
            println!("{}\t{}\t{}\t{}", convention.name(), value, encoded, decoded);
        }
    }
}
