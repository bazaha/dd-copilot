# ledd_modules.py
# Implements the 4 LLM-powered modules of the LEDD step[cite: 154].
# All prompts are based on Appendix A .

import os
from openai import OpenAI
from typing import List, Tuple, Dict

# Initialize the LLM client
# The paper uses GPT-4o [cite: 225, 279]
client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

def _call_llm(prompt: str, model: str = "gpt-4o") -> str:
    """Helper function to call the LLM."""
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}]
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"Error calling LLM: {e}")
        return f"Error: {e}"

def run_interaction_analysis_llm(plip_report: str, smiles_string: str) -> str:
    """
    LLM_I: Identifies key fragments based on the PLIP report[cite: 189].
    Prompt based on Figure 8 [cite: 530-536].
    
    Args:
        plip_report: The raw output from PLIP.
        smiles_string: The SMILES string of the molecule[cite: 531].

    Returns:
        A formatted report of key fragments.
    """
    prompt = f"""
    The interaction analysis results are as follows: [{plip_report}]
    The smiles string of the molecule is: [{smiles_string}]

    [Important] Using the information from the interaction analysis and the fragment labels, based on the coordinates matching, you need to identify the key fragment on the molecule that conduct the interaction with the protein pocket.
    [Important] The format should be, which fragment can interact with which residue in the protein pocket. For example: The fragment 'ethanol' can interact with the residue 'ASP123' in the protein pocket.
    [Important] It should be at fragment level, instead of atom level. You need use the information from the fragment labels to identify which atom belongs to which fragment.
    """
    
    # This is LLM_I [cite: 191]
    return _call_llm(prompt)

def get_design_steps(original_smiles: str, interaction_analysis: str, reflections_summary: str) -> str:
    """
    LLM_D (Part 1): Proposes modification steps[cite: 193].
    Prompt based on Figure 9 [cite: 561-583].
    
    Args:
        original_smiles: The x_0 SMILES string[cite: 562].
        interaction_analysis: The I_0 report from run_interaction_analysis_llm[cite: 564].
        reflections_summary: A summary of previous reflections (R)[cite: 582].

    Returns:
        The modification steps (D_i).
    """
    prompt = f"""
    [Instruction]
    This is the original molecule: [{original_smiles}]
    This is the interaction analysis: [{interaction_analysis}]
    Based on the interaction analysis, design modifications to the original molecule. Your job is scaffold hopping: change the core scaffold structure while retaining key pharmacophores.

    [Design Objectives]
    1. The modified molecule should be more stable and easier to synthesize than the original molecule. The new fragments should be common, stable and not weird.
    2. The modified molecule should retain key properties of the original molecule, such as shape, size, and functionality.
    3. The modified molecule should contain the key interaction types with the same residues as the original molecule.
    4. The original molecule may contain uncommon or unstable fragments. Identify these fragments and replace them with more common and stable counterparts, ensuring that the modifications retain key properties of the original molecule, such as shape, size, and functionality. For instance, you might replace cyclohexadiene with benzene.
    5. The modified molecule should be more like a drug candidate than the original molecule.

    [Design Requirements]
    1. Do not modify the molecule too much.
    2. Please only give the modification steps, do not generate smiles by yourself. We will use another agent to generate the new molecule based on your design.

    [Experience Summary]
    We have done some modifications before. You can learn from the previous designs and reflections to make better modifications.
    Here is the summary of the previous designs and reflections: [{reflections_summary}]

    Now, give us the modification suggestions and requirements.
    """
    # This is the first part of LLM_D [cite: 197-198]
    design_steps = _call_llm(prompt) # This is D_i
    return design_steps
    
def generate_smiles_from_steps(original_smiles: str, design_steps: str) -> str:
    """
    LLM_D (Part 2): Generates a new SMILES string based on design steps[cite: 198].
    Prompt based on Figure 10 [cite: 630-635].
    
    Args:
        original_smiles: The original x_0 SMILES string.
        design_steps: The D_i output from get_design_steps.

    Returns:
        The new molecule SMILES string (x_i).
    """
    prompt = f"""
    This is the original molecule: [{original_smiles}]
    This is the modification designed by the design expert: [{design_steps}]
    
    Change the molecule structure based on the modification designed by the design expert. Importantly, the modified molecule should be valid and make sense in the context of medicinal chemistry.
    
    Now please only return the smiles string of the generated molecule. The smiles string should be enclosed in a pair of $$$. For example: $$$cccc$$$
    """
    
    # This is the second part of LLM_D
    response = _call_llm(prompt) # This generates x_i
    
    # Extract SMILES from the $$$ delimiters
    try:
        smiles = response.split('$$$')[1]
        return smiles
    except Exception as e:
        print(f"Error parsing SMILES from LLM response: {e}\nResponse: {response}")
        return "" # Return empty string on failure

def run_reflection_module(original_smiles: str, original_interaction: str, 
                        design_steps: str, new_smiles: str, new_interaction: str) -> str:
    """
    LLM_R: Evaluates the design and provides feedback[cite: 199].
    Prompt based on Figure 11 [cite: 644-657].
    
    Args:
        original_smiles (x_0): The starting molecule.
        original_interaction (I_0): The starting interaction report.
        design_steps (D_i): The design steps that were proposed.
        new_smiles (x_i): The newly generated molecule.
        new_interaction (I_i): The new molecule's interaction report.

    Returns:
        Reflection feedback (R_i).
    """
    prompt = f"""
    [Instruction]
    This is the original molecule structure: [{original_smiles}]
    This is the interaction analysis of this molecule and the protein pocket: [{original_interaction}]
    
    This is the modification design generated by you: [{design_steps}]
    This is the molecule structure designed based on your modification: [{new_smiles}]
    This is the interaction analysis generated by interaction export agent: [{new_interaction}]

    Previously, we asked you to modify a molecule to get a new molecule that binds better to the protein pocket. We analyzed the binding of the new molecule to the protein pocket and put it together with the binding before the modification for comparison.
    
    Based on these analyses, you need to reflect on the previous modification and provide feedback on the design. Besides, we hope you can find out which fragments inside the structure of these two molecules are useful for binding to the protein pocket.
    
    Please use critical thinking to analyze, pointing out both the good and the bad points. Your reflection is:
    """
    
    # This is LLM_R [cite: 201]
    reflection = _call_llm(prompt) # This is R_i
    return reflection

def run_selection_module(design_candidates: List[Dict]) -> str:
    """
    LLM_S: Selects the best molecule from all N candidates [cite: 205-206].
    Prompt based on Figure 14 [cite: 752-765].
    
    Args:
        design_candidates: A list of dictionaries, where each is:
                           {'smiles': x_i, 'interaction_report': I_i}

    Returns:
        The SMILES string of the best selected molecule (x_best).
    """
    
    # Build the prompt dynamically
    prompt = """
    [Instruction]
    Given a protein pocket and a number of different molecules, I need you to find a molecule that is best suited to bind this protein pocket. We will provide you with interaction reports for each molecule and protein pocket and ask you to make choices based on this information. You should consider both the binding analysis and whether the molecule has potential to be a real drug. You should output the reason and the smiles string of the chosen molecule. The smiles string should be enclosed in a pair of $$$. For example: ... (The reason) The chosen smiles is: $$$CCO$$$
    """
    
    for i, candidate in enumerate(design_candidates):
        prompt += f"""
        ---
        This is the molecule structure: [{candidate['smiles']}]
        This is the interaction analysis of this molecule and the protein pocket: [{candidate['interaction_report']}]
        """
    
    prompt += "\nPlease think step by step:"
    
    # This is LLM_S [cite: 210]
    response = _call_llm(prompt) # This response contains x_best
    
    # Extract SMILES from the $$$ delimiters
    try:
        smiles = response.split('$$$')[1]
        print("--- Selection Module Reason ---")
        print(response.split('$$$')[0])
        print("-------------------------------")
        return smiles
    except Exception as e:
        print(f"Error parsing SMILES from LLM response: {e}\nResponse: {response}")
        return design_candidates[0]['smiles'] # Default to first one on failure