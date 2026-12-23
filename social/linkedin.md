A developer wants a small API. The platform team wants a standard deployment. A chat prompt can bridge that gap, but it shouldn’t have permission to deploy.

I built a preview-only developer platform that takes a bounded natural-language request and generates a Dockerfile, private Kubernetes manifests, and a Terraform review plan.

The intent classifier proposes a template. A separate policy check decides what is allowed. The Kubernetes preview starts at zero replicas, and Terraform plans only a local metadata record. Unsupported requests stop before files are written.

Six tests passed, the Terraform plan was inspected, and the generated container answered its readiness endpoint in a disposable local test.

What would you automate first in a developer portal: getting a draft ready for review, or getting an approved change shipped?

Follow for more practical DevOps and platform engineering projects.

Project: https://github.com/ohjeffkuston/reviewed-developer-platform
