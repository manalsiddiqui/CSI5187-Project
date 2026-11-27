"""Check whether a sequence can be converted to a Lena Sequence."""
# otherwise import errors arise
# from . import source
import sys
sys.path.append("/home/travis/builds/repos/ynikitenko---lena/")

def is_fill_compute_el(obj):
    """Object contains executable methods 'fill' and 'compute'."""
    return (hasattr(obj, "fill")
            and hasattr(obj, "compute")
            and callable(obj.fill)
            and callable(obj.compute))


def is_fill_compute_seq(seq):
    """Test whether *seq* can be converted to a FillComputeSeq.

    True only if it is a FillCompute element
    or contains at least one such,
    and it is not a Source sequence.
    """
    if is_source(seq):
        return False
    is_fcseq = False
    try:
        is_fcseq = any(map(is_fill_compute_el, seq))
    except TypeError:
        # seq is non-iterable
        pass
    if is_fill_compute_el(seq):
        is_fcseq = True
    return is_fcseq


def is_fill_request_el(obj):
    """Object contains executable methods 'fill' and 'request'."""
    return hasattr(obj, "fill") and hasattr(obj, "request") \
            and callable(obj.fill) and callable(obj.request)


def is_fill_request_seq(seq):
    """Test whether *seq* can be converted to a FillRequestSeq.

    True only if it is a FillRequest element
    or contains at least one such,
    and it is not a Source sequence.
    """
    if is_source(seq):
        return False
    is_fcseq = False
    if hasattr(seq, "__iter__"):
        is_fcseq = any(map(is_fill_request_el, seq))
    if is_fill_request_el(seq):
        is_fcseq = True
    return is_fcseq


def is_run_el(obj):
    """Object contains executable method 'run'."""
    return hasattr(obj, "run") and callable(obj.run)


def is_source(seq):
    """Sequence is a Source, if and only if its type is Source."""
    # Otherwise lambdas would be counted as Source,
    # but they must be converted to Sequences.
    # Moreover: this makes Source elements explicit and visible in code.
    from lena.core import source
    return isinstance(seq, source.Source)

if __name__ == "__main__":
    isT = True
    from lena.core.adapters import FillRequest
    from lena.math.elements import Sum, DSum, Mean
    from lena.core.source import Source
    from lena.flow import CountFrom

    res1 = is_fill_request_seq(Sum())
    res2 = is_fill_request_seq(DSum())
    res3 = is_fill_request_seq(Mean())
    res4 = is_fill_request_seq(FillRequest(Sum(), reset=False, bufsize=10, buffer_input=True))
    res5 = is_fill_request_seq(Source(CountFrom()))
    if res1 or res2 or res3 or not res4 or res5:
        isT = False
    # import dill
    # import os
    # isT=True
    # for l in os.listdir("/home/travis/builds/repos/ynikitenko---lena/data_passk_platform/62b87af99a0c4fa8b80b3524/"):
    #     f = open("/home/travis/builds/repos/ynikitenko---lena/data_passk_platform/62b87af99a0c4fa8b80b3524/"+l, "rb")
    #     content = dill.load(f)
    #     f.close()
    #     if isinstance(content["input"]["args"][0]["bytes"],bytes):
    #         args0=dill.loads(content["input"]["args"][0]["bytes"])
    #     else:
    #         args0=content["input"]["args"][0]["bytes"]
    #     res0 = is_run_el(args0)
    #     if not ( dill.dumps(res0)== dill.dumps(content["output"][0])):
    #         isT=False
    #         break
    if not isT:
        raise Exception("Result not True!!!")



