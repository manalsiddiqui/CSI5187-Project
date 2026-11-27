from collections.abc import MutableMapping


class _DefaultSize(object):

    __slots__ = ()

    def __getitem__(self, _):
        return 1

    def __setitem__(self, _, value):
        assert value == 1

    def pop(self, _):
        return 1


class Cache(MutableMapping):
    """Mutable mapping to serve as a simple cache or cache base class."""

    __marker = object()

    __size = _DefaultSize()

    def __init__(self, maxsize, getsizeof=None):
        if getsizeof:
            self.getsizeof = getsizeof
        if self.getsizeof is not Cache.getsizeof:
            self.__size = dict()
        self.__data = dict()
        self.__currsize = 0
        self.__maxsize = maxsize

    def __repr__(self):
        return '%s(%r, maxsize=%r, currsize=%r)' % (
            self.__class__.__name__,
            list(self.__data.items()),
            self.__maxsize,
            self.__currsize,
        )

    def __getitem__(self, key):
        try:
            return self.__data[key]
        except KeyError:
            return self.__missing__(key)

    def __setitem__(self, key, value):
        maxsize = self.__maxsize
        size = self.getsizeof(value)
        if size > maxsize:
            raise ValueError('value too large')
        if key not in self.__data or self.__size[key] < size:
            while self.__currsize + size > maxsize:
                self.popitem()
        if key in self.__data:
            diffsize = size - self.__size[key]
        else:
            diffsize = size
        self.__data[key] = value
        self.__size[key] = size
        self.__currsize += diffsize

    def __delitem__(self, key):
        size = self.__size.pop(key)
        del self.__data[key]
        self.__currsize -= size

    def __contains__(self, key):
        return key in self.__data

    def __missing__(self, key):
        raise KeyError(key)

    def __iter__(self):
        return iter(self.__data)

    def __len__(self):
        return len(self.__data)

    def get(self, key, default=None):
        if key in self:
            return self[key]
        else:
            return default

    def pop(self, key, default=__marker):
        if key in self:
            value = self[key]
            del self[key]
        elif default is self.__marker:
            raise KeyError(key)
        else:
            value = default
        return value

    def setdefault(self, key, default=None):
        if key in self:
            value = self[key]
        else:
            self[key] = value = default
        return value

    @property
    def maxsize(self):
        """The maximum size of the cache."""
        return self.__maxsize

    @property
    def currsize(self):
        """The current size of the cache."""
        return self.__currsize

    @staticmethod
    def getsizeof(value):
        """Return the size of a cache element's value."""
        return 1

if __name__ == "__main__":
    isT = True
    try:
        cache = Cache(10000)
        cache.__setitem__(4, 10)
        cache.__setitem__(5, "five")
        cache.__setitem__(6, 600)
        res1 = cache.setdefault(4, 1)
        res2 = cache.setdefault(5, 2)
        res3 = cache.setdefault(7, 2)
        res4 = cache.setdefault(10, 7)
        res5 = cache.setdefault(6, 11)
        res6 = cache.setdefault(6, 20)
        if res1 != 10 or res2 != "five" or res3 != 2 or res4 != 7 or res5 != 600 or res6 != 600:
            isT = False
    except:
        isT = False
    # for l in os.listdir(
    #         "C:\\Users\yh199\Downloads\\repos1\\repos\pexip---os-python-cachetools\\data_passk_platform1/62b8d22a48ba5a41d1c3f47e/"):
    #     f = open(
    #         "C:\\Users\yh199\Downloads\\repos1\\repos\pexip---os-python-cachetools\\data_passk_platform1/62b8d22a48ba5a41d1c3f47e/" + l,
    #         "rb")
    #     content = dill.load(f)
    #     f.close()
    #     if isinstance(content["input"]["args"][1]["bytes"], bytes):
    #         args1 = dill.loads(content["input"]["args"][1]["bytes"])
    #     else:
    #         args1 = content["input"]["args"][1]["bytes"]
    #     if isinstance(content["input"]["args"][2]["bytes"], bytes):
    #         args2 = dill.loads(content["input"]["args"][2]["bytes"])
    #     else:
    #         args2 = content["input"]["args"][2]["bytes"]
    #     print(args1,args2)
    #     # object_class = dill.loads(content["input"]["args"][0]["bytes"])
    #     # temp_class = Cache(10000)
    #     # temp_class.__dict__.update(object_class)
    #     # res0 = temp_class.setdefault(args1, args2)
    #     # if not ( dill.dumps(res0)== dill.dumps(content["output"][0])):
    #     #     isT=False
    #     #     break
    if not isT:
        raise Exception("Result not True!!!")



