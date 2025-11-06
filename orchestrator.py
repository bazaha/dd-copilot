# orchestrator.py
# Main script to run the CIDD pipeline.

import ledd_modules
import external_tools
import logging
from typing import List, Dict

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def run_cidd_pipeline(protein_pocket_file: str, num_designs: int = 5) -> str:
    """
    Executes the full CIDD pipeline.
    
    Args:
        protein_pocket_file: Path to the target protein pocket (e.g., .pdb).
        num_designs (N): The number of design-reflection cycles[cite: 225].

    Returns:
        The SMILES string of the final, optimized molecule (x_best).
    """
    
    logging.info(f"--- Starting CIDD Pipeline for {protein_pocket_file} with {num_designs} designs ---")

    # 1. SBIG Step: Generate initial molecule (x_0) [cite: 147, 152]
    # In a real implementation, SBIG (e.g., DecompDiff) would just give x_0.
    # We'd then run docking/PLIP to get I_0.
    # The placeholder function bundles this for simplicity.
    x_0, I_0_plip = external_tools.run_sbic_generation(protein_pocket_file)
    if not x_0:
        logging.error("SBIG step failed to generate a molecule.")
        return ""
    
    # Use LLM_I to process the raw PLIP report into a usable analysis [cite: 175, 189]
    I_0_analysis = ledd_modules.run_interaction_analysis_llm(I_0_plip, x_0)
    logging.info(f"Generated raw molecule x_0: {x_0}")
    
    # 2. LEDD Step: Iterative Refinement [cite: 154]
    reflections_summary = "No previous reflections."
    design_candidates: List[Dict] = []
    
    for i in range(num_designs):
        logging.info(f"--- Starting Design Cycle {i+1}/{num_designs} ---")
        
        # a. Design Module (LLM_D) gets steps (D_i) [cite: 177, 193]
        D_i = ledd_modules.get_design_steps(x_0, I_0_analysis, reflections_summary)
        
        # b. Design Module (LLM_D) generates new SMILES (x_i) [cite: 177, 198]
        x_i = ledd_modules.generate_smiles_from_steps(x_0, D_i)
        if not x_i:
            logging.warning(f"Design step {i+1} failed to generate SMILES. Skipping.")
            continue
        logging.info(f"Generated candidate molecule x_{i+1}: {x_i}")
            
        # c. Interaction Analysis (External Tools + LLM_I) [cite: 178]
        I_i_plip = external_tools.get_interaction_analysis(x_i, protein_pocket_file)
        I_i_analysis = ledd_modules.run_interaction_analysis_llm(I_i_plip, x_i)
        
        design_candidates.append({'smiles': x_i, 'interaction_report': I_i_analysis})
        
        # d. Reflection Module (LLM_R) generates feedback (R_i) [cite: 179]
        R_i = ledd_modules.run_reflection_module(
            original_smiles=x_0,
            original_interaction=I_0_analysis,
            design_steps=D_i,
            new_smiles=x_i,
            new_interaction=I_i_analysis
        )
        logging.info(f"Reflection R_{i+1}: {R_i[:100]}...")
        
        # Update reflections summary for the next loop [cite: 181]
        reflections_summary += f"\n\n--- Reflection on Design {i+1} ---\n{R_i}"

    # 3. Selection Step (LLM_S) [cite: 182, 205]
    if not design_candidates:
        logging.error("No valid candidates were generated.")
        return ""
        
    logging.info("--- Running Selection Module ---")
    x_best = ledd_modules.run_selection_module(design_candidates)
    
    logging.info(f"--- CIDD Pipeline Complete. ---")
    logging.info(f"Original Molecule (x_0): {x_0}")
    logging.info(f"Best Molecule (x_best): {x_best}")
    
    return x_best

if __name__ == "__main__":
    # Example usage:
    # Set your OPENAI_API_KEY environment variable first.
    # export OPENAI_API_KEY='your_api_key_here'
    
    # The input is a PDB file for the target pocket.
    # The external_tools.py must be implemented for this to work.
    try:
        final_molecule = run_cidd_pipeline(protein_pocket_file="target_pocket.pdb", num_designs=5)
        if final_molecule:
            print(f"\nFinal Optimized Molecule: {final_molecule}")
        else:
            print("\nPipeline failed to produce a molecule.")
    except Exception as e:
        print(f"\nAn error occurred. Did you set your API key and implement 'external_tools.py'?")
        print(f"Error: {e}")