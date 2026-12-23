# From a Developer Request to a Reviewable Infrastructure Plan

![A developer request goes through a bounded intent classifier and policy checks before generating Docker, Kubernetes and Terraform previews for human review.](../docs/architecture.png)

A developer can describe a service in one sentence. Granting that sentence deployment authority is a different decision. I built a small internal developer platform that turns a supported request into reviewable files and stops before apply.

A local labeled-example classifier routes the workload request. A separate policy check restricts names, environments and vocabulary, so a high similarity score cannot authorize production, public endpoints, extra commands or access to credentials. This is a transparent classifier, not an LLM. It abstains when it encounters requests outside the supported Python HTTP service template.

The renderer produces a pinned Dockerfile, a local health service, a private Kubernetes Service with a zero-replica Deployment, a Terraform review record and a decision manifest. The Kubernetes preview uses a non-root user, no mounted service-account token and dropped capabilities. Terraform uses a built-in metadata resource, not an AWS or Kubernetes provider. The separate validation script inspects a real local plan and rejects changes other than that metadata resource.

Six tests covered refusal paths, non-overwriting output and manifest policy. Terraform validated the template and planned exactly one built-in metadata record; no apply ran. A disposable local container returned ready over loopback and was removed. The Kubernetes manifests were checked, not deployed.

A real internal platform would add catalog ownership, authenticated requests, signed approved images, policy checks and a separate deployment workflow. I'd measure time to a reviewable change and unsupported-intent escape rate. In an interview, I'd explain why learning the request and authorizing infrastructure must remain separate decisions.

[GitHub project](https://github.com/ohjeffkuston/reviewed-developer-platform)
