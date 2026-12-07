terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = "us-east-1"
}

resource "aws_instance" "web" {
  count         = 2
  ami           = "ami-0c02fb55956c7d316"
  instance_type = "t3.micro"

  tags = {
    Environment = "staging"
    Owner       = "platform"
  }
}

resource "aws_db_instance" "postgres" {
  identifier        = "bluefin-staging"
  engine            = "postgres"
  instance_class    = "db.m5.2xlarge"
  allocated_storage = 20

  tags = {
    Environment = "staging"
    Owner       = "platform"
  }
}
