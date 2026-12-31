def create_user(name, roles=[]):
    """Create a user record.

    Every user gets the 'viewer' role, plus any extra roles passed in.
    """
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
