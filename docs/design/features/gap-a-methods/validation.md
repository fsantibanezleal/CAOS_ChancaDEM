# Adversarial validation: Gap A: three held-out predictors against the setting-only line

For each requirement of [`requirements.md`](requirements.md), the check that tries to break it: what was planted or refuted, and the adversarial test that plants it. A row is evidence that the requirement can fail, not only that it passes.

| requirement | adversarial check | gate |
|---|---|---|
| GA-001 | the held-out survey's measured throughput and power are replaced by values far from the truth: the prediction, k, the penalty, the singular values and the coefficients must not move | `tests/test_hp500_gap_a_methods.py::test_adversarial_the_stiff_subspace_prediction_ignores_the_held_out_targets` |
| GA-002 | the same planted change must leave the prediction and the choice of rho, a, b and the penalty as they were | `tests/test_hp500_gap_a_methods.py::test_adversarial_the_multifidelity_prediction_ignores_the_held_out_targets` |
| GA-003 | the same planted change must leave the stack's prediction, its weights and its members' predictions as they were, while a change of a TRAINING survey does move them | `tests/test_hp500_gap_a_methods.py::test_adversarial_the_stack_prediction_and_weights_ignore_the_held_out_targets`, `tests/test_hp500_gap_a_methods.py::test_adversarial_a_training_survey_that_changes_does_move_the_choice` |
| GA-004 | a planted interval that is not the bootstrap's is found by recomputing it with the comparison module | `tests/contracts/test_hp500_subspace.py::test_adversarial_drifted_documents_are_rejected` |
| GA-005 | a method that fails exactly one clause of the rule (a gain of 2.9 points, a worse other target, an interval reaching above 0, a margin of 1.4, unstable weights) is killed by that clause alone | `tests/test_hp500_gap_a_methods.py::test_adversarial_each_clause_of_the_accept_rule_kills_alone`, `tests/test_hp500_gap_a_methods.py::test_adversarial_each_clause_of_the_stack_rule_kills_alone` |
| GA-006 | planted documents (a verdict the rule does not give, a pass that is not the conjunction, a prediction that is not its error, a weight vector off the simplex, a field outside the schema) are rejected | `tests/contracts/test_hp500_subspace.py::test_adversarial_drifted_documents_are_rejected` |
| GA-007 | the document built without CrusherBayes holds the strict stack unchanged and says the member is absent; the variant with it carries no verdict | `tests/contracts/test_hp500_subspace.py::test_adversarial_without_crusherbayes_the_stack_runs_without_that_member_and_says_so` |
| GA-008 | a survey table that is not there: nothing is written and the readiness row is missing, never available | `tests/contracts/test_hp500_subspace.py::test_adversarial_a_missing_survey_table_writes_nothing_and_readiness_says_missing` |
