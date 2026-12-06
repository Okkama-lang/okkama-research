import unittest
from token_count import scan

class Tokens(unittest.TestCase):
    def test_wrap_and_indent(self):
        dense = 'if (x <= 0) return new Failed(Error.invalid_amount);'
        spread = 'if (x <= 0)\n    return new Failed(\n        Error.invalid_amount\n    ); // note'
        self.assertEqual([(k,v) for _,k,v in scan(dense)],[(k,v) for _,k,v in scan(spread)])

    def test_comments_in_strings_and_range(self):
        self.assertEqual(list(scan('"// text /*" /* real comment */')), [(1,'literal','"// text /*"')])
        self.assertEqual([v for _,_,v in scan('0..=end')],['0','..=','end'])
