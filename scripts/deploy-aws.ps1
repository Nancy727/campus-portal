# Creates the whole AWS environment with CloudFormation. Run from the project folder in PowerShell:
#   .\scripts\deploy-aws.ps1 -KeyName my-key -GitRepoUrl https://github.com/<you>/campus-portal.git
# Needs: AWS CLI v2 configured (`aws configure`) and an EC2 key pair in the chosen region.
param(
  [Parameter(Mandatory = $true)] [string] $KeyName,
  [Parameter(Mandatory = $true)] [string] $GitRepoUrl,
  [string] $Region = "ap-south-1",
  [string] $StackName = "campus-portal",
  [string] $InstanceType = "t3.small"
)
$ErrorActionPreference = "Stop"

$myIp = (Invoke-RestMethod -Uri "https://checkip.amazonaws.com").Trim() + "/32"
Write-Host "Your IP: $myIp (only this IP can reach SSH / Jenkins / Grafana / Prometheus)"

$db = Read-Host "Database password (letters+digits, 8+ chars)"
$admin = Read-Host "Portal admin password (8+ chars)"
$graf = Read-Host "Grafana admin password (8+ chars)"

$start = Get-Date
aws cloudformation deploy `
  --region $Region `
  --stack-name $StackName `
  --template-file infra/campus-portal.yml `
  --parameter-overrides KeyName=$KeyName MyIp=$myIp GitRepoUrl=$GitRepoUrl InstanceType=$InstanceType `
      DbPassword=$db AdminPassword=$admin GrafanaPassword=$graf
if ($LASTEXITCODE -ne 0) { throw "CloudFormation deploy failed. Check the Events tab in the AWS console." }

$mins = [math]::Round(((Get-Date) - $start).TotalMinutes, 1)
Write-Host "`nStack ready in $mins min. The EC2 host needs ~5-8 more minutes to build the containers.`n"
aws cloudformation describe-stacks --region $Region --stack-name $StackName `
  --query "Stacks[0].Outputs[].[OutputKey,OutputValue]" --output table
