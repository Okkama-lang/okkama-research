#[path = "../model.rs"]
mod model;
use model::{Payment, observe};

fn main() {
    let before = Payment::authorized();
    let current = std::cell::RefCell::new(before);
    current.borrow().capture(100);
    observe("current", &current.borrow());
}
