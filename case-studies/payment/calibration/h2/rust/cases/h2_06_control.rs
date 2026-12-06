#[path = "../model.rs"]
mod model;
use model::{Payment, observe};

fn main() {
    let before = Payment::authorized();
    let after = before.capture(100).unwrap();
    observe("current", &after);
    observe("audit", &before);
    observe("audit", &after);
}
