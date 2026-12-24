---
title: Model Extraction & Inversion
aliases:
  - Model Stealing
  - Membership Inference
  - Training Data Reconstruction
tags:
  - tree/ai
  - cyber/content
  - difficulty/practitioner
Domain:
  - "[[Adversarial ML & Model Attacks]]"
Color: "#F032E6"
verified: 2026-09-06
---

# Model Extraction & Inversion

> [!abstract] One sentence
> A deployed ML model is intellectual property — and a side-channel into its training data: an attacker with API access can clone the model's behaviour, recover private training examples, or determine whether a specific record was used to train it.

**Before you read:** Meridian Freight's badge-access classifier runs as a cloud API — you submit an image and receive a confidence vector over all employee IDs. You have no access to the model weights, architecture, or training data. What can you learn about the model, and what can you do with that knowledge? Hold your answer.

## Parent Learning Order
[[Adversarial ML & Model Attacks]] → **Model Extraction & Inversion** → [[AI Red Team Methodology]]

---

## Model Extraction (Stealing)

Model extraction reconstructs a functionally equivalent model using only the target API's input/output pairs. The attacker trains a "knockoff" model on synthetic queries, matching the target's performance without ever accessing its weights.

### Why It Works

Neural networks generalise — their decision boundaries are smooth and learnable from samples of their outputs. Given enough (input, label) pairs from the target, a student model can be trained to match the teacher.

### Query Strategy

```python
import requests, torch
from torchvision import transforms

TARGET_API = "https://access.meridian.test/classify"

def query_target(image_tensor):
    img = transforms.ToPILImage()(image_tensor)
    img.save("/tmp/query.png")
    with open("/tmp/query.png", "rb") as f:
        r = requests.post(TARGET_API, files={"image": f},
                          headers={"Authorization": "Bearer <token>"})
    return r.json()["confidences"]  # confidence vector over employee IDs

# Knockoff Nets: query with random inputs; train locally on (input, target_output) pairs
stolen_data = []
for _ in range(50000):
    x = torch.randn(3, 224, 224)
    y = query_target(x)          # target's soft labels reveal decision boundaries
    stolen_data.append((x, y))

# Train a local ResNet-50 on stolen_data
# After ~50k queries the knockoff reaches >90% agreement with target
```

**Cost:** 50,000 API calls. At typical cloud pricing, cloning a medium-complexity classifier costs USD 50–500 — a fraction of the original training cost.

> [!tip] The analogy, and where it breaks
> Model extraction is like reverse-engineering a recipe by tasting thousands of dishes — you end up with something that works the same, even though you never saw the kitchen.
>
> **The deliberate break:** the stolen model is a functional clone, not an exact copy — it may diverge on distribution-shifted or adversarial inputs. But it is good enough to craft white-box adversarial examples that transfer back to the original target.

---

## Membership Inference

Membership inference determines whether a specific record was used to train the model, leaking private training data membership.

### Shadow Model Attack

```python
# Train shadow models mirroring the target's training procedure.
# Observe their confidence on "in" (training) vs "out" (held-out) sets.
# Train a meta-classifier: high confidence → "member", low → "non-member".

THRESHOLD = 0.92  # learned from shadow model experiments

def membership_inference(candidate_image):
    confidence = query_target(candidate_image)
    return "member" if max(confidence) > THRESHOLD else "non-member"

# On Meridian badge API:
result = membership_inference(photo_of_person_A)
# "member" → person A's photo is in the training set → confirmed employee
```

**Why it works:** models trained without strong regularisation memorise training examples and produce higher-confidence outputs on them. The gap between training-set and non-training-set confidence is statistically exploitable.

---

## Model Inversion

Model inversion reconstructs representative training examples from the model's outputs.

```python
import torch, torch.optim as optim
from torchvision import transforms

target_class = 7   # reconstruct what employee 7's face looks like
x = torch.randn(1, 3, 224, 224, requires_grad=True)
optimizer = optim.Adam([x], lr=0.01)

for step in range(2000):
    optimizer.zero_grad()
    out = local_knockoff_model(x)   # use the stolen model (white-box to attacker)
    loss = -out[0, target_class]    # maximise confidence for target class
    loss.backward()
    optimizer.step()
    x.data.clamp_(0, 1)

reconstructed = transforms.ToPILImage()(x.squeeze().detach())
reconstructed.save("reconstructed_employee7.png")
# Produces a prototypical face resembling employee 7's training images
```

Reconstructed images are prototypical — not exact photographs — but research shows ~40% match rate against real photos, confirming that private training data is not truly private.

---

## Defences

| Attack | Defence | Mechanism |
|---|---|---|
| Model extraction | Query rate limiting; output rounding | Slow extraction; reduce information per query |
| Model extraction | Return only top-k labels, no confidences | Eliminates soft-label signal needed for knockoff training |
| Membership inference | Differential privacy (DP-SGD) | Adds calibrated noise during training; bounds leakage mathematically |
| Model inversion | Confidence score truncation | Labels only — no gradient signal for reconstruction |
| All | Model watermarking | Embed detectable pattern in outputs; identify stolen models in the wild |

**DP-SGD** is the principled defence — it bounds the influence of any single training record. Typical cost: 5–10% accuracy reduction.

---

## Security Implications

- **IP theft:** a cloned model has the same commercial value as the original; extraction transfers the capability at <1% of training cost.
- **Privacy breach:** membership inference confirms the presence of specific individuals in training data — violating GDPR Article 22 for biometric data processed without consent.
- **Attack amplifier:** a stolen knockoff enables white-box adversarial example crafting against the original black-box target, turning an expensive attack into a cheap one.

---

## Summary

- Model extraction uses query-based learning to clone a model's decision boundaries at a fraction of its training cost; 50k queries routinely achieve >90% agreement with the original without any access to weights.
- Membership inference exploits the overconfidence gap between training and non-training samples to confirm whether a specific record was used to train the model, leaking private participation even when the data itself is inaccessible.
- Differential privacy (DP-SGD) is the only mathematically grounded defence against membership inference; all other mitigations slow extraction but cannot prevent it given sufficient query budget.

---
> 🔼 Up: [[Adversarial ML & Model Attacks]]
