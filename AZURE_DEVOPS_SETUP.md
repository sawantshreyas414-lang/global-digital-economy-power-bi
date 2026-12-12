# Azure DevOps setup

1. Create a free Azure DevOps project and connect the GitHub repository.
2. Under **Pipelines**, choose **New pipeline**, select the repository, and point it to `portfolio_power_bi/azure-pipelines.yml`.
3. Import `azure_devops_work_items.csv` from **Boards > Queries > Import work items** or recreate the hierarchy manually if CSV import is unavailable for the organisation.
4. Protect `main` with a pull-request build validation policy.
5. For Power BI Service deployment, create a service principal, grant it access only to the intended workspace, and keep credentials in a secured variable group.
6. Add a deployment stage only after the local validation stage passes. Use the official Power BI/Fabric REST APIs or the Power BI automation tools extension.

The included pipeline deliberately stops at a validated release artifact because publishing requires an organisation tenant, workspace IDs, and credentials. No secret should be committed to this repository.
