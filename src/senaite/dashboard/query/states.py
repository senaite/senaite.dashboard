# -*- coding: utf-8 -*-
"""Which permissions a user has in a workflow state, without the object.

A permission an object's workflow manages comes from the map of its
state: the roles the state grants it to. A role the user has on the
whole site is a role on every object below it, and a local role can add
a permission but never take one away. So when the state grants the
permission to a role of the site the user has, every object in that
state grants it to them, and the object need not be woken up to ask.

Anything else is asked of the object: a state that acquires the
permission from the parent, a role the user only has locally (a client
contact on their client, the owner of an object), and a type whose
permission more than one workflow manages.
"""

from bika.lims import api


def get_managing_workflows(portal_type, permission):
    """The workflows of the type that manage the permission."""
    wf_tool = api.get_tool("portal_workflow")
    return [workflow for workflow in wf_tool.getWorkflowsFor(portal_type)
            if permission in workflow.permissions]


def is_granted(state, permission, roles):
    """Whether the state grants the permission to one of the roles.

    The map keeps a tuple for a state that grants the permission on its
    own, and a list for one that acquires it from the parent as well:
    that one depends on the parent, so it does not count.
    """
    granted = (state.permission_roles or {}).get(permission)
    return isinstance(granted, tuple) and bool(roles.intersection(granted))


def get_granted_states(portal_type, permission, roles):
    """The states in which the permission is granted to the roles,
    whatever the object; empty when that cannot be told."""
    workflows = get_managing_workflows(portal_type, permission)
    if len(workflows) != 1:
        return frozenset()
    return frozenset(state.getId() for state
                     in workflows[0].states.objectValues()
                     if is_granted(state, permission, roles))


def has_permission(brain, permission, env):
    """Whether the user has the permission on the object of the brain,
    from its state where the state tells, from the object otherwise."""
    cache = env.__dict__.setdefault("granted_states", {})
    key = (brain.portal_type, permission)
    if key not in cache:
        cache[key] = get_granted_states(
            brain.portal_type, permission, set(env.roles))
    if brain.review_state in cache[key]:
        return True
    return env.can(permission, api.get_object(brain))
