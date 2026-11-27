# -*- coding: utf-8 -*-
"""
This module offers general convenience and utility functions for dealing with
datetimes.

.. versionadded:: 2.7.0
"""
from __future__ import unicode_literals

from datetime import datetime, time


def today(tzinfo=None):
    """
    Returns a :py:class:`datetime` representing the current day at midnight

    :param tzinfo:
        The time zone to attach (also used to determine the current day).

    :return:
        A :py:class:`datetime.datetime` object representing the current day
        at midnight.
    """

    dt = datetime.now(tzinfo)
    return datetime.combine(dt.date(), time(0, tzinfo=tzinfo))


def default_tzinfo(dt, tzinfo):
    """
    Sets the ``tzinfo`` parameter on naive datetimes only

    This is useful for example when you are provided a datetime that may have
    either an implicit or explicit time zone, such as when parsing a time zone
    string.

    .. doctest::

        >>> from dateutil.tz import tzoffset
        >>> from dateutil.parser import parse
        >>> from dateutil.utils import default_tzinfo
        >>> dflt_tz = tzoffset("EST", -18000)
        >>> print(default_tzinfo(parse('2014-01-01 12:30 UTC'), dflt_tz))
        2014-01-01 12:30:00+00:00
        >>> print(default_tzinfo(parse('2014-01-01 12:30'), dflt_tz))
        2014-01-01 12:30:00-05:00

    :param dt:
        The datetime on which to replace the time zone

    :param tzinfo:
        The :py:class:`datetime.tzinfo` subclass instance to assign to
        ``dt`` if (and only if) it is naive.

    :return:
        Returns an aware :py:class:`datetime.datetime`.
    """
    if dt.tzinfo is not None:
        return dt
    else:
        return dt.replace(tzinfo=tzinfo)


def within_delta(dt1, dt2, delta):
    """
    Useful for comparing two datetimes that may a negilible difference
    to be considered equal.
    """
    delta = abs(delta)
    difference = dt1 - dt2
    return -delta <= difference <= delta

if __name__ == "__main__":
    # import dill
    # import os
    from tz.tz import tzutc, tzfile


    arg = [datetime(2014, 9, 14, 9, 30, tzinfo=tzutc()),
           datetime(2014, 9, 14, 9, 30)]

    args1 = tzfile('/usr/share/zoneinfo/America/New_York')

    res = ['2014-09-14 09:30:00+00:00',
           '2014-09-14 09:30:00-04:00']
    isT = True
    for args0, target in zip(arg, res):
        res0 = str(default_tzinfo(args0,args1))
        print(res0)
        if res0 != target:
            isT=False
    # for l in os.listdir(
    #         "D:/fse/python_test/repos/pexip---os-python-dateutil/data_passk_platform1/62b8a7b2755ee91dce50a4a7/"):
    #     f = open(
    #         "D:/fse/python_test/repos/pexip---os-python-dateutil/data_passk_platform1/62b8a7b2755ee91dce50a4a7/" + l,
    #         "rb")
    #     content = dill.load(f)
    #     f.close()
    #     if isinstance(content["input"]["args"][0]["bytes"], bytes):
    #         args0 = dill.loads(content["input"]["args"][0]["bytes"])
    #     else:
    #         args0 = content["input"]["args"][0]["bytes"]
    #     if isinstance(content["input"]["args"][1]["bytes"], bytes):
    #         args1 = dill.loads(content["input"]["args"][1]["bytes"])
    #     else:
    #         args1 = content["input"]["args"][1]["bytes"]
    #     print(args0)
    #     print(args1)
    #     args0 = datetime(2014, 9, 14, 9, 30)
    #     args1 = tzlocal()
    #     print(content["output"][0])
    #     res0 = default_tzinfo(args0, args1)
    #     res0 = str(res0)
    #     print(res0)
    #     if not ( dill.dumps(res0)== dill.dumps(content["output"][0])):
    #         isT=False
    if not isT:
        raise Exception("Result not True!!!")



