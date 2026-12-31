def create_user(name, roles=None):
    """Create a user record.

    Every user gets the 'viewer' role, plus any extra roles passed in.
    """
    # Fix: a mutable default ([]) is shared by every call, and appending to
    # the caller's list changed it. Build a new list on every call instead.
    roles = list(roles) if roles is not None else []
    roles.append("viewer")
    return {"name": name, "roles": roles}


if __name__ == "__main__":
    admin_roles = ["admin"]
    alice = create_user("alice", admin_roles)
    bob = create_user("bob")
    carol = create_user("carol")

    print(alice)        # expected: {'name': 'alice', 'roles': ['admin', 'viewer']}
    print(bob)          # expected: {'name': 'bob', 'roles': ['viewer']}
    print(carol)        # expected: {'name': 'carol', 'roles': ['viewer']}
    print(admin_roles)  # expected: ['admin']
