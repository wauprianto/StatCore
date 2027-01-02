use statcore_engine::{moments, pearson_r, welch_components};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let a = [81.0, 85.0, 90.0, 87.0, 92.0];
    let b = [76.0, 79.0, 83.0, 80.0, 85.0];
    println!("Moments: {:?}", moments(&a)?);
    println!("Pearson coefficient: {:.12}", pearson_r(&a, &b)?);
    println!("Welch components: {:?}", welch_components(&a, &b)?);
    Ok(())
}
