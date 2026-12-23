# Review-Only Internal Developer Platform

Turn one supported natural-language request into a reviewable Python HTTP service preview. This project focuses on offline intent routing and the handoff from a request to a checked plan. Unlike the earlier Backstage policy project, it generates three coordinated artifacts from one input and validates them without a shared platform or cloud account.

![A developer request goes through a bounded intent classifier and policy checks before generating Docker, Kubernetes and Terraform previews for human review.](docs/architecture.png)

```sh
python3 -m unittest discover -s tests -v
python3 idp.py 'scaffold a python http service named billing-api in development' --out preview
bash scripts/plan-check.sh
bash scripts/container-smoke.sh
```

Requires Python 3.10+; the plan check uses Terraform 1.6+ and the container smoke uses a local Docker daemon. The scripts use disposable output. The smoke checks the generated service over localhost and removes its container. Kubernetes is a preview, not a running deployment.

The router compares token sets against labeled examples using Jaccard similarity. A separate deterministic policy requires a conservative name, approved environment, unambiguous Python HTTP intent and safe vocabulary. It rejects unsupported stacks, production, public services and trailing instructions. There is no LLM, shell execution from the request, API credential, or cloud permission. The preview is generated only to a new directory; after a local I/O failure, discard the partial preview and retry with a new path.

The Dockerfile pins a reviewed base image reference. Kubernetes uses a private ClusterIP, zero replicas, a local non-pulling image reference, resource limits and restricted security settings. Terraform uses only built-in `terraform_data` to preview metadata; no cloud provider, backend, network call, apply or cluster action is needed. The JSON plan check requires exactly one built-in create proposal. A plan file is still sensitive if real customer inputs are added; this project does not persist plan files by default.

**Validation:** six tests cover routing, rejection, overwrite prevention and preview policy. Local Terraform validated and produced one metadata create, zero changes and zero destroys. The generated Docker service returned `ready` over loopback. No Kubernetes API or cloud infrastructure was mutated.

**Measure next:** time from request to reviewable diff and the rate at which unsupported requests are incorrectly accepted, using blinded requests before broadening the catalog. In an interview, contrast model confidence with authorization and explain the separation between preview, human review and any future deployment workflow.

References: [Terraform plan](https://developer.hashicorp.com/terraform/cli/commands/plan), [terraform_data](https://developer.hashicorp.com/terraform/language/resources/terraform-data), and [Kubernetes Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/).
