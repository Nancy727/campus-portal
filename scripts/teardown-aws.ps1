# Deletes everything the stack created (VPC, EC2, security group...). Run after every session to stop billing.
param([string] $Region = "ap-south-1", [string] $StackName = "campus-portal")
aws cloudformation delete-stack --region $Region --stack-name $StackName
Write-Host "Deleting $StackName ..."
aws cloudformation wait stack-delete-complete --region $Region --stack-name $StackName
Write-Host "Deleted. Nothing from this project is running in AWS now."
