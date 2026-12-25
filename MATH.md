# Math and science calculators

Run these examples from the repository root. Each command uses the same packaged helper available to the agent. The last column gives one field checked in the test suite. The full JSON can contain other results, assumptions and precision flags.

Arithmetic, probability, statistics and physical science use Python 3.10+ with the standard library. Algebra, trigonometry and calculus need a [prepared SymPy environment](README.md#symbolic-math). Use the activated interpreter for those examples. No network or service credentials are needed at runtime.

For a question like `log xyz`, confirm the base, the meaning of the product and the variable values. Use [logarithms](skills/arithmetic/logarithms/SKILL.md) for one number or [evaluate-expression](skills/algebra-trigonometry/evaluate-expression/SKILL.md) for `log(x*y*z,2)`. Write products explicitly. Formulas use `**` for powers and explicit fractions for non-integer constants.

Keep the exact fraction or symbolic expression when available. A decimal may be rounded even when an exact fraction exists. Normal probabilities are floating-point estimates. Science answers depend on the model and the input units. A Taylor polynomial is a local approximation.

## Arithmetic

| Skill | Example command | Checked value |
| --- | --- | --- |
| [exact-addition](skills/arithmetic/exact-addition/SKILL.md) | `python3 -I -S skills/arithmetic/exact-addition/scripts/arithmetic.py add 0.1 0.2` | `exact` = `3/10` |
| [exact-subtraction](skills/arithmetic/exact-subtraction/SKILL.md) | `python3 -I -S skills/arithmetic/exact-subtraction/scripts/arithmetic.py sub 9 2 1` | `exact` = `6` |
| [exact-multiplication](skills/arithmetic/exact-multiplication/SKILL.md) | `python3 -I -S skills/arithmetic/exact-multiplication/scripts/arithmetic.py mul 1.2 3/4` | `exact` = `9/10` |
| [exact-division](skills/arithmetic/exact-division/SKILL.md) | `python3 -I -S skills/arithmetic/exact-division/scripts/arithmetic.py div 7 3` | `exact` = `7/3` |
| [fraction-arithmetic](skills/arithmetic/fraction-arithmetic/SKILL.md) | `python3 -I -S skills/arithmetic/fraction-arithmetic/scripts/arithmetic.py add 1/3 1/6 1` | `exact` = `3/2` |
| [percentage-change](skills/arithmetic/percentage-change/SKILL.md) | `python3 -I -S skills/arithmetic/percentage-change/scripts/arithmetic.py percent 80 100` | `exact` = `25` |
| [powers-and-roots](skills/arithmetic/powers-and-roots/SKILL.md) | `python3 -I -S skills/arithmetic/powers-and-roots/scripts/arithmetic.py root 27 3` | `exact` = `3` |
| [logarithms](skills/arithmetic/logarithms/SKILL.md) | `python3 -I -S skills/arithmetic/logarithms/scripts/arithmetic.py log 8 2` | `exact` = `3` |
| [scientific-notation](skills/arithmetic/scientific-notation/SKILL.md) | `python3 -I -S skills/arithmetic/scientific-notation/scripts/arithmetic.py scientific 0.00012` | `scientific` = `1.2e-4` |
| [ratio-proportions](skills/arithmetic/ratio-proportions/SKILL.md) | `python3 -I -S skills/arithmetic/ratio-proportions/scripts/arithmetic.py ratio 12 18` | `ratio` = `2:3` |

## Probability & Statistics

| Skill | Example command | Checked value |
| --- | --- | --- |
| [probability-events](skills/probability-statistics/probability-events/SKILL.md) | `python3 -I -S skills/probability-statistics/probability-events/scripts/statistics_calc.py events 0.4 0.5 0.2` | `union` = `7/10` |
| [conditional-probability](skills/probability-statistics/conditional-probability/SKILL.md) | `python3 -I -S skills/probability-statistics/conditional-probability/scripts/statistics_calc.py conditional 0.2 0.5` | `probability` = `2/5` |
| [bayes-theorem](skills/probability-statistics/bayes-theorem/SKILL.md) | `python3 -I -S skills/probability-statistics/bayes-theorem/scripts/statistics_calc.py bayes 0.2 0.8 0.1` | `posterior` = `2/3` |
| [combinations-permutations](skills/probability-statistics/combinations-permutations/SKILL.md) | `python3 -I -S skills/probability-statistics/combinations-permutations/scripts/statistics_calc.py count 5 2` | `combinations` = `10` |
| [binomial-probability](skills/probability-statistics/binomial-probability/SKILL.md) | `python3 -I -S skills/probability-statistics/binomial-probability/scripts/statistics_calc.py binomial 4 2 0.5` | `probability` = `3/8` |
| [normal-probability](skills/probability-statistics/normal-probability/SKILL.md) | `python3 -I -S skills/probability-statistics/normal-probability/scripts/statistics_calc.py normal 0 1 -1 1` | `probability` = `0.6826894921370859` |
| [descriptive-statistics](skills/probability-statistics/descriptive-statistics/SKILL.md) | `python3 -I -S skills/probability-statistics/descriptive-statistics/scripts/statistics_calc.py describe 1 2 2 3` | `mean` = `2` |
| [sample-variance](skills/probability-statistics/sample-variance/SKILL.md) | `python3 -I -S skills/probability-statistics/sample-variance/scripts/statistics_calc.py variance 1 2 3` | `sample_variance` = `1` |
| [linear-regression](skills/probability-statistics/linear-regression/SKILL.md) | `python3 -I -S skills/probability-statistics/linear-regression/scripts/statistics_calc.py regression 1 3 2 5 3 7` | `slope` = `2` |

## Algebra & Trigonometry

| Skill | Example command | Checked value |
| --- | --- | --- |
| [evaluate-expression](skills/algebra-trigonometry/evaluate-expression/SKILL.md) | `python3 -I skills/algebra-trigonometry/evaluate-expression/scripts/symbolic.py evaluate 'log(x*y*z,2)' x=2 y=4 z=8` | `answer` = `6` |
| [simplify-polynomial](skills/algebra-trigonometry/simplify-polynomial/SKILL.md) | `python3 -I skills/algebra-trigonometry/simplify-polynomial/scripts/symbolic.py polynomial '(x+1)**2-x**2'` | `answer` = `2*x + 1` |
| [solve-linear-equation](skills/algebra-trigonometry/solve-linear-equation/SKILL.md) | `python3 -I skills/algebra-trigonometry/solve-linear-equation/scripts/symbolic.py linear 2 -8` | `x` = `4` |
| [solve-quadratic-equation](skills/algebra-trigonometry/solve-quadratic-equation/SKILL.md) | `python3 -I skills/algebra-trigonometry/solve-quadratic-equation/scripts/symbolic.py quadratic 1 -5 6` | `real_roots` = `["2","3"]` |
| [linear-system](skills/algebra-trigonometry/linear-system/SKILL.md) | `python3 -I skills/algebra-trigonometry/linear-system/scripts/symbolic.py system 1 1 1 6 1 -1 0 -1 0 1 1 5` | `z` = `3` |
| [vector-operations](skills/algebra-trigonometry/vector-operations/SKILL.md) | `python3 -I skills/algebra-trigonometry/vector-operations/scripts/symbolic.py vector 1 0 0 0 1 0` | `cross` = `["0","0","1"]` |
| [trigonometry](skills/algebra-trigonometry/trigonometry/SKILL.md) | `python3 -I skills/algebra-trigonometry/trigonometry/scripts/symbolic.py trig sin 30 deg` | `answer` = `1/2` |

## Calculus

| Skill | Example command | Checked value |
| --- | --- | --- |
| [derivative](skills/calculus/derivative/SKILL.md) | `python3 -I skills/calculus/derivative/scripts/symbolic.py derivative 'x**3+2*x' x` | `answer` = `3*x**2 + 2` |
| [multivariable-gradient](skills/calculus/multivariable-gradient/SKILL.md) | `python3 -I skills/calculus/multivariable-gradient/scripts/symbolic.py gradient 'x*y+z**2'` | `gradient.z` = `2*z` |
| [indefinite-integral](skills/calculus/indefinite-integral/SKILL.md) | `python3 -I skills/calculus/indefinite-integral/scripts/symbolic.py integral '3*x**2' x` | `answer` = `x**3` |
| [definite-integral](skills/calculus/definite-integral/SKILL.md) | `python3 -I skills/calculus/definite-integral/scripts/symbolic.py definite 'x**2' x 0 3` | `answer` = `9` |
| [limit](skills/calculus/limit/SKILL.md) | `python3 -I skills/calculus/limit/scripts/symbolic.py limit 'sin(x)/x' x 0` | `answer` = `1` |
| [taylor-polynomial](skills/calculus/taylor-polynomial/SKILL.md) | `python3 -I skills/calculus/taylor-polynomial/scripts/symbolic.py taylor 'exp(x)' x 0 2` | `answer` = `x**2/2 + x + 1` |

## Physical Science

| Skill | Example command | Checked value |
| --- | --- | --- |
| [unit-conversion](skills/physical-science/unit-conversion/SKILL.md) | `python3 -I -S skills/physical-science/unit-conversion/scripts/science.py convert 68 F C` | `value` = `20` |
| [kinematics-constant-acceleration](skills/physical-science/kinematics-constant-acceleration/SKILL.md) | `python3 -I -S skills/physical-science/kinematics-constant-acceleration/scripts/science.py kinematics 2 3 4` | `displacement.value` = `32` |
| [newton-second-law](skills/physical-science/newton-second-law/SKILL.md) | `python3 -I -S skills/physical-science/newton-second-law/scripts/science.py force 5 -2` | `value` = `-10` |
| [kinetic-energy](skills/physical-science/kinetic-energy/SKILL.md) | `python3 -I -S skills/physical-science/kinetic-energy/scripts/science.py kinetic 2 3` | `value` = `9` |
| [ohms-law](skills/physical-science/ohms-law/SKILL.md) | `python3 -I -S skills/physical-science/ohms-law/scripts/science.py ohm 0.25 20` | `value` = `5` |
| [ideal-gas-law](skills/physical-science/ideal-gas-law/SKILL.md) | `python3 -I -S skills/physical-science/ideal-gas-law/scripts/science.py gas 1 300 0.025` | `value` = `99773.55141783888` |
| [wave-speed](skills/physical-science/wave-speed/SKILL.md) | `python3 -I -S skills/physical-science/wave-speed/scripts/science.py wave 5 2` | `value` = `10` |
| [measurement-uncertainty](skills/physical-science/measurement-uncertainty/SKILL.md) | `python3 -I -S skills/physical-science/measurement-uncertainty/scripts/science.py uncertainty sum 2 0.3 4 0.4` | `standard_uncertainty` = `0.5` |
