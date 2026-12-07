import numpy as np
import pytest

from fintechguard_agents.evaluation import evaluate_multiclass_classifier


class FixedClassifier:
    classes_ = np.array(["billing", "refund", "technical"])

    def predict_proba(self, texts):
        return np.array(
            [
                [0.8, 0.1, 0.1],
                [0.2, 0.7, 0.1],
                [0.1, 0.2, 0.7],
                [0.6, 0.3, 0.1],
            ]
        )

    def predict(self, texts):
        return np.array(["billing", "refund", "technical", "billing"])


def test_multiclass_metrics_include_auc_and_class_error_interpretation():
    metrics = evaluate_multiclass_classifier(
        FixedClassifier(),
        ["a", "b", "c", "d"],
        ["billing", "refund", "technical", "refund"],
    )

    assert 0.0 <= metrics["roc_auc_ovr_macro"] <= 1.0
    assert metrics["per_class"]["refund"]["false_negatives"] == 1
    assert metrics["per_class"]["refund"]["false_positives"] == 0
    assert "falsos negativos" in (
        metrics["per_class"]["refund"]["interpretation"]
    )
    assert len(metrics["confusion_matrix"]) == 3


def test_multiclass_metrics_reject_unseen_validation_labels():
    with pytest.raises(ValueError, match="classes ausentes"):
        evaluate_multiclass_classifier(
            FixedClassifier(),
            ["a"],
            ["unknown"],
        )
