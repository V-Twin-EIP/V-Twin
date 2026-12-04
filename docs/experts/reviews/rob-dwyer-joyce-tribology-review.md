# Expert Review – Rob Dwyer-Joyce – Tribology / Wear

> Status: Expert feedback received – technical analysis in progress.  
> Related task: [#36 – Expert collaboration](https://github.com/V-Twin-EIP/V-Twin/issues/36)  
> Related technical issue: [#4 – Validation protocol and reference datasets](https://github.com/V-Twin-EIP/V-Twin/issues/4)

## 1. Expert information

| Field | Details |
|---|---|
| Name | Prof. Rob Dwyer-Joyce |
| Institution | University of Sheffield |
| Specialty | Tribology, piston ring–liner lubrication, friction and oil-film measurement |
| Contact owner | Pacien |
| Contact date | 2026-11-17 |
| Response received | 2026-11-19 |
| Contact method | Email |
| Topic | Independent validation of the piston ring–cylinder liner friction and wear model |

## 2. Initial request

### Context

We are a team of five students at Epitech developing V-Twin, an open-source engine digital twin. The project combines a software model that simulates engine behaviour and estimates wear with a digital twin profile fed by real measurements from a reference engine.

### Question sent

For a model of friction and wear at the piston ring–cylinder liner interface, which experimental measurements would you recommend using as independent references to validate the model? In particular, would oil-film thickness and friction force be suitable measurements, and what operating conditions should be considered?

We are particularly interested in understanding how to select reliable reference measurements for our planned comparison of two oils.

## 3. Expert response

Prof. Rob Dwyer-Joyce replied by email and shared two scientific papers relevant to the question. He also invited us to contact him again if further clarification is needed.

### Documents received

**Paper 1 – Experimental and numerical investigations of oil film formation and friction in a piston ring–liner contact**

- Authors: Emin Y. Avan, Andrew Spencer, Rob S. Dwyer-Joyce, Andreas Almqvist and Roland Larsson.
- Journal: Proceedings of the Institution of Mechanical Engineers, Part J: Journal of Engineering Tribology, 2013, Vol. 227(2), pp. 126–140.
- DOI: https://doi.org/10.1177/1350650112464706

**Paper 2 – An experimental and numerical investigation of frictional losses and film thickness for four cylinder liner variants for a heavy duty diesel engine**

- Authors: Andrew Spencer, Emin Yusuf Avan, Andreas Almqvist, Rob S. Dwyer-Joyce and Roland Larsson.
- Journal: Proceedings of the Institution of Mechanical Engineers, Part J: Journal of Engineering Tribology, 2013, Vol. 227(12), pp. 1319–1333.
- DOI: https://doi.org/10.1177/1350650113491244

## 4. Analysis of the shared research

### 4.1 Independent measurements

The two papers demonstrate the use of two complementary experimental measurements:

| Measurement | Experimental method | Purpose |
|---|---|---|
| Friction force | Force transducer | Measures the tangential friction force between the piston ring and cylinder liner |
| Oil-film thickness | Ultrasonic sensors | Measures the lubricant film separating the two surfaces |

The first paper uses a reciprocating test rig to reproduce the ring–liner contact. Friction is measured over the cycle, while ultrasonic sensors measure the minimum oil-film thickness at several positions.

The second paper also compares experimentally measured friction and film thickness with numerical predictions, using four different cylinder liner surface variants.

### 4.2 Importance of operating conditions

The experiments show that the contact behaviour depends on several operating parameters:

- **Sliding speed:** influences the formation of the lubricant film.
- **Normal load:** affects the minimum film thickness and the contact between surface asperities.
- **Lubricant viscosity:** has a significant influence on film thickness and friction.
- **Temperature:** affects lubricant viscosity and therefore lubrication behaviour.
- **Surface roughness:** influences friction and the transition between lubrication regimes.

These parameters should be controlled and recorded when comparing experimental measurements with simulation results.

### 4.3 Main findings

The papers report that:

- Experimental friction measurements correlate well with numerical predictions in the investigated test conditions.
- Ultrasonic measurements provide useful independent data for understanding lubrication and validating film-thickness predictions.
- The contact can operate in different lubrication regimes, including boundary, mixed and full-film lubrication.
- Differences between experimental and simulated film thickness can arise from uncertainties in lubricant properties, particularly viscosity, and from cavitation.
- Surface roughness can significantly influence friction.

### 4.4 Limitations identified

The experimental methods also have limitations that should be considered:

- Ultrasonic film-thickness measurements are affected by cavitation and by the lubricant properties used to process the signals.
- The effective lubricant viscosity inside the contact may differ from its bulk value because of temperature and shear heating.
- Bench test rigs do not perfectly reproduce all operating conditions of a real engine.
- Contact geometry and alignment can introduce differences between experiments and numerical models.

## 5. Implications for V-Twin

The shared research supports using friction force and oil-film thickness as complementary reference measurements for validating the lubrication and friction behaviour of the piston ring–liner model.

| V-Twin aspect | Implication |
|---|---|
| Friction model | Compare predicted friction force with independent experimental measurements |
| Lubrication model | Compare predicted minimum oil-film thickness with ultrasonic measurements, where available |
| Operating conditions | Record and control speed, load, lubricant viscosity and temperature |
| Model assumptions | Consider surface roughness, lubrication regimes and cavitation |
| Two-oil comparison | Keep operating conditions consistent when comparing the behaviour of two lubricants |

**Important distinction:** friction force and oil-film thickness measurements can help validate the lubrication and friction parts of the model. They do not, on their own, directly validate the predicted wear rate. A separate wear measurement or reference dataset would be needed for that purpose.

## 6. Proposed actions and decisions

| Item | Proposed action | Status |
|---|---|---|
| Friction validation | Identify how friction force could be used as an independent reference for the model | To be assessed |
| Film-thickness validation | Investigate whether ultrasonic film-thickness data could be used as a reference dataset | To be assessed |
| Operating conditions | Define the conditions that must be controlled and recorded during validation | To be defined |
| Two-oil comparison | Check whether both oils can be compared under identical operating conditions | To be defined |
| Wear validation | Identify an additional independent measurement for validating wear predictions | To be investigated |

No implementation or model change is considered completed at this stage. The team must review these recommendations and agree on the resulting technical decisions.

## 7. Follow-up

Prof. Rob Dwyer-Joyce explicitly invited the team to contact him again if further clarification is needed.

Possible follow-up questions:

- Which experimental setup would be the most realistic and accessible for our validation objectives?
- What additional measurement would you recommend to validate actual wear predictions?
- What should we consider when comparing two oils with different viscosity characteristics?
