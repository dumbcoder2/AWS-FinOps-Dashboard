
import boto3
from datetime import date

def get_aws_cost():
    client = boto3.client("ce", region_name="us-east-1")

    end_date = date.today()
    start_date = end_date.replace(day=1)

    response = client.get_cost_and_usage(
        TimePeriod={
            "Start": start_date.isoformat(),
            "End": end_date.isoformat()
        },
        Granularity="MONTHLY",
        Metrics=["UnblendedCost"]
    )

    results = response["ResultsByTime"]

    if not results:
        return 0.0

    return float(
        results[0]["Total"]["UnblendedCost"]["Amount"]
    )

def get_aws_cost_by_service():
    client = boto3.client("ce", region_name="us-east-1")

    end_date = date.today()
    start_date = end_date.replace(day=1)

    response = client.get_cost_and_usage(
        TimePeriod={
            "Start": start_date.isoformat(),
            "End": end_date.isoformat()
        },
        Granularity="MONTHLY",
        Metrics=["UnblendedCost"],
        GroupBy=[
            {
                "Type": "DIMENSION",
                "Key": "SERVICE"
            }
        ]
    )

    results = response["ResultsByTime"]

    if not results:
        return {}

    services = {}

    for group in results[0]["Groups"]:
        service_name = group["Keys"][0]
        amount = float(group["Metrics"]["UnblendedCost"]["Amount"])
        services[service_name] = amount

    return services


if __name__ == "__main__":
    costs = get_aws_cost_by_service()

    print("\nAWS Service-wise Monthly Cost")
    for service, amount in costs.items():
        print(f"{service}: ${amount:.6f}")
