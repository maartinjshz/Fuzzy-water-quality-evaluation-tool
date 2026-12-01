# Method description

The tool assesses the ecological quality of rivers. It uses fuzzy
logic to make mmore objective evalaution that the clasical "One out - all out" principle. 

## Classical approach

Using the "One out - all out" principle means, that for the final evaluation we simply take the worst individual measurement and set its quality as the final quality.  

The weakness of this rule is that a small change in one value near a class
boundary can change the final class completely.

* LVĢMC, 2025.  [Ūdensobjektu ekoloģiskās kvalitātes novērtējums Gaujas,
  Daugavas, Lielupes un Ventas upju baseinu apgabalos](https://goodwater.lv/wp-content/uploads/2026/06/C13D6_Deliverable_ekologiska_kvalitate.pdf), LIFE GoodWater IP, Rīga, 134. lpp.  

## Fuzzy approach

1. **Fuzzification.** Each measurement space is covered with (5) fuzzy sets, wher each set coresponds to a water quality class. For now, fuzzy triangle numers are used to ver measurement spaces. These triangle numbers are made so that they perserve the quality intervals in the [report](https://goodwater.lv/wp-content/uploads/2026/06/C13D6_Deliverable_ekologiska_kvalitate.pdf)
2. **Rules.** Because membership functions for class labels can be ordered from best to worst quality, we can assign indexes to them (5 is the worst). To perserve the "One out - all out" principle, we use implication to map measurements to final quality and map to the highest index eevaluated at the right hand side of the implication.  One rule is generated for every combination of classes.
3. **Fuzzy operators.** AND is computed with a T-norm (the minimum is the
   simplest choice). The implication is a fuzzy implication, so its value lies
   between 0 and 1 and shows how plausible the conclusion is. For example,
   with the Łukasiewicz implication, 0.65 ⇒ 0.45 gives 0.80, while
   0.65 ⇒ 1 gives 1.
4. **Aggregation.** The results of all rules are combined into one
   membership function over the quality scale, discretised on a grid of
   points.
5. **Defuzzification.** The final value is the **Mean of Maxima (MoM)**: the
   mean of the x-values where the aggregated membership function reaches its
   maximum.

The full description of the methodology used can be cound at:

* Zemlītis, M., Grigorenko, O. (2026). Implicative Fuzzy Rules Systems in Water Quality Evaluation and Reasoning. In: Vantaggi, B., et al. Information Processing and Management of Uncertainty in Knowledge-Based Systems. IPMU 2026. Communications in Computer and Information Science, vol 3019. Springer, Cham. [https://doi.org/10.1007/978-3-032-28994-0_20](https://doi.org/10.1007/978-3-032-28994-0_20)

## Application in the tool

- **Physico-chemical result.** The five indicators (BOD5, N/NH4+, Ntot, O2,
  Ptot) are evaluated for each station and year against the thresholds for
  the selected river type, using the scheme above.
- **Biological result.** The available river components are combined in the
  same way: macrophytes (MIR), zoobenthos, phytobenthos (IPS) and
  phytoplankton. Components without data are left out.
- **Final quality.** The physico-chemical and biological results are
  combined by a second fuzzy inference using a 5×5 rule table. The output is
  shown as a final quality class.

## Settings

The inference can be adjusted in the settings window:

| Setting | Meaning |
| --- | --- |
| `type_of_modifier` | Implication operator used in the rules |
| `type_of_tnorm` | T-norm used for AND |
| `number_of_grid_points` | Resolution of the discretised quality scale |
| `aggregate_with_same_tnorm` | Whether aggregation uses the same T-norm |

 