"""Publica o ELEVEN BRAIN em uma instância EC2 (Amazon Linux 2023) na conta AWS configurada no ambiente.

Uso: python deploy/deploy_ec2.py            (cria ou atualiza)
Requer credenciais AWS no ambiente. Cria: bucket S3 privado (pacote do app), role IAM com
permissão apenas para invocar modelos no Bedrock e ler o pacote, security group (porta 80) e a instância.
"""
import io, json, os, tarfile, time, sys
import boto3

REGION = os.environ.get("AWS_DEFAULT_REGION", "us-east-1")
NAME = "eleven-brain"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL = os.environ.get("BEDROCK_MODEL_ID", "us.anthropic.claude-sonnet-4-5-20250929-v1:0")

s = boto3.Session(region_name=REGION)
ec2, iam, s3, ssm, sts = s.client("ec2"), s.client("iam"), s.client("s3"), s.client("ssm"), s.client("sts")
account = sts.get_caller_identity()["Account"]
bucket = f"{NAME}-app-{account}-{REGION}"


def package():
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for item in ["app", "static", "requirements.txt"]:
            tar.add(os.path.join(ROOT, item), arcname=item,
                    filter=lambda t: None if "__pycache__" in t.name or t.name.endswith(".db") else t)
    return buf.getvalue()


def ensure_bucket():
    try:
        s3.head_bucket(Bucket=bucket)
    except Exception:
        kw = {} if REGION == "us-east-1" else {"CreateBucketConfiguration": {"LocationConstraint": REGION}}
        s3.create_bucket(Bucket=bucket, **kw)
        s3.put_public_access_block(Bucket=bucket, PublicAccessBlockConfiguration={k: True for k in ["BlockPublicAcls", "IgnorePublicAcls", "BlockPublicPolicy", "RestrictPublicBuckets"]})
    s3.put_object(Bucket=bucket, Key="app.tar.gz", Body=package())


def ensure_role():
    role = f"{NAME}-ec2-role"
    try:
        iam.get_role(RoleName=role)
    except iam.exceptions.NoSuchEntityException:
        iam.create_role(RoleName=role, AssumeRolePolicyDocument=json.dumps({"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Principal": {"Service": "ec2.amazonaws.com"}, "Action": "sts:AssumeRole"}]}))
    iam.put_role_policy(RoleName=role, PolicyName=f"{NAME}-min", PolicyDocument=json.dumps({"Version": "2012-10-17", "Statement": [
        {"Effect": "Allow", "Action": ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream", "bedrock:Converse"], "Resource": "*"},
        {"Effect": "Allow", "Action": ["s3:GetObject"], "Resource": f"arn:aws:s3:::{bucket}/*"}]}))
    iam.attach_role_policy(RoleName=role, PolicyArn="arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore")
    try:
        iam.get_instance_profile(InstanceProfileName=role)
    except iam.exceptions.NoSuchEntityException:
        iam.create_instance_profile(InstanceProfileName=role)
        iam.add_role_to_instance_profile(InstanceProfileName=role, RoleName=role)
        time.sleep(12)
    return role


def ensure_sg():
    vpc = ec2.describe_vpcs(Filters=[{"Name": "isDefault", "Values": ["true"]}])["Vpcs"][0]["VpcId"]
    sgs = ec2.describe_security_groups(Filters=[{"Name": "group-name", "Values": [f"{NAME}-web"]}, {"Name": "vpc-id", "Values": [vpc]}])["SecurityGroups"]
    if sgs:
        return sgs[0]["GroupId"]
    sg = ec2.create_security_group(GroupName=f"{NAME}-web", Description="ELEVEN BRAIN HTTP", VpcId=vpc)["GroupId"]
    ec2.authorize_security_group_ingress(GroupId=sg, IpPermissions=[{"IpProtocol": "tcp", "FromPort": 80, "ToPort": 80, "IpRanges": [{"CidrIp": "0.0.0.0/0"}]}])
    return sg


USER_DATA = f"""#!/bin/bash
set -euxo pipefail
dnf install -y python3.11 python3.11-pip
mkdir -p /opt/eleven-brain
cat > /usr/local/bin/eleven-brain-update <<'SH'
#!/bin/bash
set -e
cd /opt/eleven-brain
aws s3 cp s3://{bucket}/app.tar.gz /tmp/app.tar.gz --region {REGION}
rm -rf app static && tar xzf /tmp/app.tar.gz
[ -d .venv ] || python3.11 -m venv .venv
.venv/bin/pip install -q -r requirements.txt boto3
rm -f data/eleven_brain.db
systemctl restart eleven-brain || true
SH
chmod +x /usr/local/bin/eleven-brain-update
cat > /etc/systemd/system/eleven-brain.service <<'UNIT'
[Unit]
Description=ELEVEN BRAIN
After=network-online.target
[Service]
WorkingDirectory=/opt/eleven-brain
Environment=AI_PROVIDER=bedrock
Environment=BEDROCK_MODEL_ID={MODEL}
Environment=AWS_DEFAULT_REGION={REGION}
Environment=AWS_REGION={REGION}
ExecStart=/opt/eleven-brain/.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 80 --workers 1
Restart=always
[Install]
WantedBy=multi-user.target
UNIT
/usr/local/bin/eleven-brain-update
systemctl daemon-reload
systemctl enable --now eleven-brain
"""


def find_instance():
    r = ec2.describe_instances(Filters=[{"Name": "tag:Name", "Values": [NAME]}, {"Name": "instance-state-name", "Values": ["pending", "running"]}])
    inst = [i for x in r["Reservations"] for i in x["Instances"]]
    return inst[0] if inst else None


def main():
    ensure_bucket()
    inst = find_instance()
    if inst:
        print("Instância existente:", inst["InstanceId"], "— atualizando via SSM")
        cmd = ssm.send_command(InstanceIds=[inst["InstanceId"]], DocumentName="AWS-RunShellScript", Parameters={"commands": ["/usr/local/bin/eleven-brain-update"]})
        cid = cmd["Command"]["CommandId"]
        for _ in range(60):
            time.sleep(5)
            try:
                inv = ssm.get_command_invocation(CommandId=cid, InstanceId=inst["InstanceId"])
            except Exception:
                continue
            if inv["Status"] not in ("Pending", "InProgress", "Delayed"):
                print("SSM:", inv["Status"], inv.get("StandardErrorContent", "")[-500:])
                break
    else:
        role = ensure_role()
        sg = ensure_sg()
        ami = ssm.get_parameter(Name="/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64")["Parameter"]["Value"]
        for attempt in range(5):
            try:
                inst = ec2.run_instances(ImageId=ami, InstanceType="t3.small", MinCount=1, MaxCount=1, SecurityGroupIds=[sg],
                                         IamInstanceProfile={"Name": role}, UserData=USER_DATA,
                                         MetadataOptions={"HttpTokens": "required", "HttpEndpoint": "enabled"},
                                         TagSpecifications=[{"ResourceType": "instance", "Tags": [{"Key": "Name", "Value": NAME}]}])["Instances"][0]
                break
            except Exception as e:
                if "Invalid IAM Instance Profile" in str(e) and attempt < 4:
                    time.sleep(10); continue
                raise
        print("Instância criada:", inst["InstanceId"])
        ec2.get_waiter("instance_running").wait(InstanceIds=[inst["InstanceId"]])
        inst = find_instance()
    ip = inst.get("PublicIpAddress") or ec2.describe_instances(InstanceIds=[inst["InstanceId"]])["Reservations"][0]["Instances"][0].get("PublicIpAddress")
    dns = ec2.describe_instances(InstanceIds=[inst["InstanceId"]])["Reservations"][0]["Instances"][0].get("PublicDnsName")
    print("URL:", f"http://{dns or ip}/")


if __name__ == "__main__":
    main()
