from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    roc_auc_score,
)


def evaluate_multiclass_classifier(model, texts, expected):
    """Calcula métricas multiclasse e diagnósticos por classe."""
    if not hasattr(model, "predict_proba"):
        raise TypeError("O classificador precisa implementar predict_proba.")

    labels = [str(label) for label in model.classes_]
    unknown_labels = set(expected) - set(labels)
    if unknown_labels:
        raise ValueError(
            f"A validação contém classes ausentes no modelo: "
            f"{sorted(unknown_labels)}"
        )

    probabilities = model.predict_proba(texts)
    predictions = model.predict(texts)

    if probabilities.shape != (len(expected), len(labels)):
        raise ValueError(
            "A matriz de probabilidades não corresponde às classes e "
            "amostras esperadas."
        )

    # O ROC-AUC multiclasse mede a separação um-contra-resto por classe.
    per_class_auc = roc_auc_score(
        expected,
        probabilities,
        labels=labels,
        multi_class="ovr",
        average=None,
    )
    report = classification_report(
        expected,
        predictions,
        labels=labels,
        output_dict=True,
        zero_division=0,
    )
    matrix = confusion_matrix(expected, predictions, labels=labels)

    per_class = {}
    for index, label in enumerate(labels):
        true_positives = int(matrix[index, index])
        false_negatives = int(matrix[index, :].sum() - true_positives)
        false_positives = int(matrix[:, index].sum() - true_positives)

        # Os contadores tornam explícito se o erro é omitir uma classe ou
        # atribuir a ela mensagens que pertencem a outras classes.
        if false_positives == 0 and false_negatives == 0:
            interpretation = (
                "Nenhum erro observado nesta classe nesta validação; "
                "isso não comprova generalização para mensagens reais."
            )
        elif false_negatives > false_positives:
            interpretation = (
                "Há mais falsos negativos: exemplos desta classe foram "
                "atribuídos a outras classes."
            )
        elif false_positives > false_negatives:
            interpretation = (
                "Há mais falsos positivos: exemplos de outras classes foram "
                "atribuídos a esta classe."
            )
        else:
            interpretation = (
                "Há falsos positivos e negativos em igual quantidade; "
                "consulte a matriz para localizar as classes confundidas."
            )

        per_class[label] = {
            "precision": float(report[label]["precision"]),
            "recall": float(report[label]["recall"]),
            "f1_score": float(report[label]["f1-score"]),
            "roc_auc_ovr": float(per_class_auc[index]),
            "support": int(report[label]["support"]),
            "true_positives": true_positives,
            "false_positives": false_positives,
            "false_negatives": false_negatives,
            "interpretation": interpretation,
        }

    return {
        "accuracy": float(accuracy_score(expected, predictions)),
        "precision_macro": float(report["macro avg"]["precision"]),
        "recall_macro": float(report["macro avg"]["recall"]),
        "f1_macro": float(report["macro avg"]["f1-score"]),
        "precision_weighted": float(report["weighted avg"]["precision"]),
        "recall_weighted": float(report["weighted avg"]["recall"]),
        "f1_weighted": float(report["weighted avg"]["f1-score"]),
        "roc_auc_ovr_macro": float(sum(per_class_auc) / len(per_class_auc)),
        "labels": labels,
        "per_class": per_class,
        "confusion_matrix": matrix.tolist(),
    }
