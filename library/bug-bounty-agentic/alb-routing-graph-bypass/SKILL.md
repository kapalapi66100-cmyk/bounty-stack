---
name: alb-routing-graph-bypass
description: 'Load balancer routing-graph bypass: the security boundary sits on one listener rule, but exposure is decided by the whole routing graph - broad rules shadow auth/IP rules by priority, the same target group is registered on a weaker ALB/listener, and the origin behind CloudFront stays internet-facing. Use on AWS ALB/CloudFront-fronted targets.'
---

# ALB ROUTING GRAPH BYPASS

Source: https://blog.doyensec.com/2026/05/25/cloudsectidbits-elbaph-alb.html
(paraphrased; verified against the page 2026-12-23).

## Checklist
1. Inventory every path to the same target: other ALBs, other listeners/ports, NLB, direct origin DNS.
2. Order listener rules by priority; look for broad rules shadowing auth/IP rules behind them.
3. Probe from outside whether the 'protected' endpoint answers without the required auth/IP via an alternate path.
4. Check X-Forwarded-For preserve mode trusted by the backend.
5. Proof ceiling: your own AWS account/lab, canary endpoint closed via the official path but open via the alternate.

## Fix direction
Audit the routing graph as a whole, restrict origin security groups to the CDN/LB, and test alternate paths in CI.
