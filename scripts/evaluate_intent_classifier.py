import json
import sys
from pathlib import Path

import joblib

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from fintechguard_agents.evaluation import evaluate_multiclass_classifier
from fintechguard_agents.grid_search_intent_classifier import (
    load_dataset,
    normalize_text,
)


MODEL_PATH = BASE_DIR / "fintechguard_agents" / "intent_classifier_v3.joblib"
TRAIN_PATH = BASE_DIR / "data" / "fintechguard_train_augmented.csv"
PAYMENT_EXAMPLES_PATH = (
    BASE_DIR / "data" / "fintechguard_train_payment_examples.csv"
)
VALIDATION_PATH = BASE_DIR / "data" / "fintechguard_validation.csv"
REPORT_PATH = (
    BASE_DIR
    / "docs"
    / "evidencias"
    / "01_classificador"
    / "metricas_v3.json"
)


def main():
    if not MODEL_PATH.is_file():
        raise FileNotFoundError(f"Modelo V3 não encontrado: {MODEL_PATH}")

    model = joblib.load(MODEL_PATH)
    train_df = load_dataset(TRAIN_PATH)
    payment_df = load_dataset(PAYMENT_EXAMPLES_PATH)
    validation_df = load_dataset(VALIDATION_PATH)

    training_texts = set(train_df["text"].map(normalize_text))
    training_texts.update(payment_df["text"].map(normalize_text))
    validation_texts = validation_df["text"].map(normalize_text)
    overlap = training_texts.intersection(validation_texts)
    if overlap:
        raise ValueError(
            f"Foram encontrados {len(overlap)} textos de validação "
            "presentes no treinamento."
        )

    metrics = evaluate_multiclass_classifier(
        model,
        validation_df["text"],
        validation_df["intent"].tolist(),
    )
    metrics["model"] = MODEL_PATH.name
    metrics["training_rows"] = len(train_df) + len(payment_df)
    metrics["validation_rows"] = len(validation_df)
    metrics["validation_source_counts"] = (
        validation_df["source"].value_counts(dropna=False).to_dict()
        if "source" in validation_df
        else {"unknown": len(validation_df)}
    )
    metrics["limitations"] = (
        "Interprete estes resultados como avaliação do dataset informado; "
        "dados sintéticos não demonstram desempenho em atendimento real."
    )

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"Relatório salvo em: {REPORT_PATH}")
    print(f"Accuracy: {metrics['accuracy']:.4f}")
    print(f"Precision macro: {metrics['precision_macro']:.4f}")
    print(f"Recall macro: {metrics['recall_macro']:.4f}")
    print(f"F1 macro: {metrics['f1_macro']:.4f}")
    print(f"ROC-AUC OVR macro: {metrics['roc_auc_ovr_macro']:.4f}")
    for label, scores in metrics["per_class"].items():
        print(
            f"{label}: precision={scores['precision']:.4f}, "
            f"recall={scores['recall']:.4f}, "
            f"F1={scores['f1_score']:.4f}, "
            f"ROC-AUC OVR={scores['roc_auc_ovr']:.4f}; "
            f"{scores['interpretation']}"
        )


if __name__ == "__main__":
    main()
