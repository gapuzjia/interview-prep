"""
SubscriptionClient - A simplified API integration module.

This client manages customer subscriptions for a SaaS platform.

Business rules:
- Subscription plans: 'basic', 'pro', 'enterprise'
- A subscription is 'active' if status == 'active' and days_remaining > 0
- A subscription is 'expiring_soon' if it is active and days_remaining <= 7
- Upgrading a subscription is only allowed if current plan is 'basic' or 'pro'
- You cannot upgrade to a plan that is the same or lower tier than the current plan
- Plan tiers: basic (1) < pro (2) < enterprise (3)
- Monthly cost: basic = 29, pro = 79, enterprise = 199
- Annual cost is monthly cost * 12 * 0.8 (20% discount)
"""

import requests


class SubscriptionError(Exception):
    pass


PLAN_TIERS = {
    "basic": 1,
    "pro": 2,
    "enterprise": 3,
}

MONTHLY_COSTS = {
    "basic": 29,
    "pro": 79,
    "enterprise": 199,
}


class SubscriptionClient:
    BASE_URL = "https://api.subscriptionsvc.com/v1"

    def __init__(self, api_key):
        self.api_key = api_key
        self.session = requests.Session()

    def get_subscription(self, customer_id):
        """
        Fetch a customer's subscription.
        Returns a dict with 'customer_id', 'plan', 'status',
        'days_remaining', 'is_active', 'is_expiring_soon'.
        is_active and is_expiring_soon are calculated locally.
        Raises SubscriptionError if customer not found.
        """
        url = f"{self.BASE_URL}/subscriptions/{customer_id}"
        response = self.session.get(url)

        if response.status_code == 404:
            raise SubscriptionError(f"Customer not found: {customer_id}")

        if response.status_code != 200:
            raise SubscriptionError(f"API error: {response.status_code}")

        data = response.json()
        status = data["subscription"]["status"]
        days_remaining = data["subscription"]["days_remaining"]

        is_active = status == "active" and days_remaining > 0
        is_expiring_soon = is_active and days_remaining <= 7

        return {
            "customer_id": data["subscription"]["customer_id"],
            "plan": data["subscription"]["plan"],
            "status": status,
            "days_remaining": days_remaining,
            "is_active": is_active,
            "is_expiring_soon": is_expiring_soon,
        }

    def upgrade_plan(self, customer_id, new_plan):
        """
        Upgrade a customer's subscription plan.
        Fetches current subscription first to validate.
        Raises SubscriptionError if:
          - new_plan is not a valid plan
          - current plan is 'enterprise' (cannot upgrade further)
          - new_plan tier is not higher than current plan tier
        Returns a dict with 'customer_id', 'old_plan', 'new_plan'.
        """
        if new_plan not in PLAN_TIERS:
            raise SubscriptionError(f"Invalid plan: {new_plan}")

        url = f"{self.BASE_URL}/subscriptions/{customer_id}"
        response = self.session.get(url)

        if response.status_code == 404:
            raise SubscriptionError(f"Customer not found: {customer_id}")

        if response.status_code != 200:
            raise SubscriptionError(f"API error: {response.status_code}")

        data = response.json()
        current_plan = data["subscription"]["plan"]

        if current_plan == "enterprise":
            raise SubscriptionError("Cannot upgrade from enterprise plan")

        if PLAN_TIERS[new_plan] <= PLAN_TIERS[current_plan]:
            raise SubscriptionError(f"Cannot upgrade from {current_plan} to {new_plan}")

        upgrade_url = f"{self.BASE_URL}/subscriptions/{customer_id}/upgrade"
        upgrade_resp = self.session.post(
            upgrade_url,
            json={"api_key": self.api_key, "plan": new_plan}
        )

        if upgrade_resp.status_code != 200:
            raise SubscriptionError(f"API error: {upgrade_resp.status_code}")

        return {
            "customer_id": customer_id,
            "old_plan": current_plan,
            "new_plan": new_plan,
        }

    def calculate_cost(self, plan, billing_cycle):
        """
        Calculate the cost for a plan and billing cycle.
        billing_cycle must be 'monthly' or 'annual'.
        Annual cost = monthly cost * 12 * 0.8.
        Returns a dict with 'plan', 'billing_cycle', 'cost'.
        Raises SubscriptionError if plan or billing_cycle is invalid.
        """
        if plan not in MONTHLY_COSTS:
            raise SubscriptionError(f"Invalid plan: {plan}")

        if billing_cycle not in ("monthly", "annual"):
            raise SubscriptionError(f"Invalid billing cycle: {billing_cycle}")

        monthly = MONTHLY_COSTS[plan]

        if billing_cycle == "monthly":
            cost = monthly
        else:
            cost = monthly * 12 * 0.8

        return {
            "plan": plan,
            "billing_cycle": billing_cycle,
            "cost": cost,
        }

    def get_expiring_subscriptions(self, subscriptions):
        """
        Given a list of subscription dicts (each with 'customer_id',
        'is_active', 'is_expiring_soon'), return only the customer_ids
        where is_expiring_soon is True.
        """
        return [s["customer_id"] for s in subscriptions if s["is_expiring_soon"]]
