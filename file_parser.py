from quadtree import Quad


def stringToTuple(input_string):
    values = input_string.split(TUPLE_SEPARATOR)
    return [int(val) for val in values]


VAR_DESERIALIZATION_TYPES = {
    "float": float,
    "int": int,
    "str": str,
    "tuple": stringToTuple
}
VAR_SERIALIZATION_TYPES = {
    float: "float",
    int: "int",
    str: "str",
    type(None): "str",
    tuple: "tuple"
}
VAR_TYPE_MARKERS = ["[", "]"]
DELIMITER = "||"
TUPLE_SEPARATOR = " "
END_OF_LINE = "\n"


def writeQuadsToFile(filename, quads):
    serialized_quad_properties = []
    for quad in quads:
        serialized_properties = ""
        for raw_property in quad.serializable_properties:
            property_type = type(raw_property)
            if property_type == tuple:
                raw_property = f"{int(raw_property[0])} {int(raw_property[1])}"
            serialized_property = f"[{VAR_SERIALIZATION_TYPES[property_type]}]{raw_property}"
            serialized_properties = f"{serialized_properties}{serialized_property}{DELIMITER}"
        serialized_properties = serialized_properties[:-2] + END_OF_LINE
        print(serialized_properties)
        serialized_quad_properties.append(serialized_properties)

    with open(filename, "w") as f:
        f.writelines(serialized_quad_properties)


def loadQuadsFromFile(filename):
    with open(filename, "r") as f:
        serialized_arguments = f.readlines()

    deserialized_arguments = []
    for argument in serialized_arguments:
        argument = argument.replace(END_OF_LINE, "")
        sections = argument.split(DELIMITER)
        arguments = []
        for section in sections:
            value_type = None
            type_marker_start = section.find(VAR_TYPE_MARKERS[0])
            type_marker_end = section.find(VAR_TYPE_MARKERS[1])
            if type_marker_start != -1 and type_marker_end != -1:
                value_type = section[type_marker_start+1:type_marker_end]
                raw_value = section.replace(VAR_TYPE_MARKERS[0] + value_type + VAR_TYPE_MARKERS[1], "")
            else:
                raw_value = section

            value = VAR_DESERIALIZATION_TYPES[value_type](raw_value)
            arguments.append(value)
        deserialized_arguments.append(arguments)

    # filter by depth
    highest_depth = -1
    arguments_by_depth = {}
    for arguments in deserialized_arguments:
        depth = arguments[-3]
        if depth > highest_depth:
            highest_depth = depth
        if depth not in arguments_by_depth:
            arguments_by_depth[depth] = []
        arguments_by_depth[depth].append(arguments)

    root_quad = None
    quads = {}
    for depth in range(highest_depth + 1):
        for arguments in arguments_by_depth[depth]:
            for i, value in enumerate(arguments):
                if value == "None":
                    arguments[i] = None
            if arguments[-2]:
                arguments[-2] = quads[arguments[-2]]
            quad = Quad(*arguments)
            if quad.depth == 0:
                root_quad = quad
            else:
                if quad.parent.children:
                    quad.parent.children.append(quad)
                else:
                    quad.parent.children = [quad]
            quads[quad.name] = quad
    return root_quad
