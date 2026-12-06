#[path = "../model.rs"]
mod model;
use model::{Payment, observe};

fn main() {
    let before = Payment::authorized();
    let _ = before.capture(100);
    observe("current", &before);
}
