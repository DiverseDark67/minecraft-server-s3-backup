# Minecraft Docker Server S3 Backup

A dedicated python script to create backups of your minecraft server and ship the backups to S3.

**NOTE**
This solution is for a localy ran Minecraft Docker compose server. Commands will not work if you don't use docker compose. The server docker image I used is itzg/minecraft-server
[Docker Image](https://hub.docker.com/r/itzg/minecraft-server)

## Adding ENV file

First create an env file named .backup.env. An example ENV can be found in the repo. Add the required info to the ENV.

```
BASE_DIR=/opt/minecraft-server # This would be the base dirrectory where your data and docker compose live
RCON_HOST=127.0.0.1 # RCON IP address to send server messages to, use different IP if you are not running the python script on your server
RCON_PORT=25575 # Most likely will be default
RCON_PASSWORD=rcon_password # RCON password, you should statically set this in your docker compose ENV otherwise it will change
S3_BUCKET=s3_bucket_name # AWS Bucket name
```

You will need to change the load_env path on line 11 in `backup_server.py`. Change to where your server will read the ENV file from.

**NOTE:** that you should also setup your AWS credentails. You can manually do that or you can run aws configure after installing the boto3 python requirement

```
aws configure
```

## Required Python Imports

The required python imports are as listed below. I recomend using a venv file for imports.

- boto3
- mcrcon
- dotenv

## Calling the Python Script

You can either manually call the python script but I recommend using a cron task with a service account. The service account will need the docker group as well as some scoped sudo permissions to create the backup. Make sure when you create the .ENV and AWS credentials that it is under the service account user.

## Common Gotcha's

Make sure you are forwarding the RCON port on your docker container image. If you only forward the server port you will not be able to connect to RCON. I recommend only forwarding RCON to 127.0.0.1 for security but if you need to call the server externally for backups you can use 0.0.0.0.