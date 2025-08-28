variable "project" { type = string }
variable "region"  { type = string  default = "us-east-1" }
variable "vpc_cidr" { type = string default = "10.20.0.0/16" }
variable "azs" { type = list(string) default = ["us-east-1a","us-east-1b","us-east-1c"] }

variable "db_username" { type = string  default = "aiint" }
variable "db_password" { type = string  default = "ChangeMe_123!" }
variable "eks_version" { type = string  default = "1.29" }
