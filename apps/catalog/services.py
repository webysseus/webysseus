from apps.catalog.models import Category, CategoryAttribute


def get_effective_category_attributes(category):
    """
    Get all applicable attributes for a category.

    Parent attributes are inherited by child categories.

    If a child category assigns the same attribute again,
    its configuration overrides the parent's configuration.

    Returns CategoryAttribute objects.
    """

    hierarchy = []
    current = category

    # Collect category hierarchy from child to root.
    while current:
        hierarchy.append(current)
        current = current.parent

    # Process from root to child.
    hierarchy.reverse()

    effective = {}

    for current_category in hierarchy:
        assignments = (
            CategoryAttribute.objects
            .filter(
                category=current_category,
                attribute__is_active=True,
            )
            .select_related("attribute")
            .order_by("sort_order", "id")
        )

        for assignment in assignments:
            effective[assignment.attribute_id] = assignment

    return sorted(
        effective.values(),
        key=lambda assignment: (
            assignment.sort_order,
            assignment.attribute.name,
        ),
    )