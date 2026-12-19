"""Card C01 passages. These tests fail in the starting state. Make them pass at level 1."""

import unittest

from kit.core.passages import split_passages


def words(count, start=0):
    return " ".join(f"w{number}" for number in range(start, start + count))


class SplitPassagesTest(unittest.TestCase):
    def test_short_text_is_one_passage(self):
        self.assertEqual(split_passages("one two three"), ["one two three"])

    def test_each_passage_has_a_maximum_of_size_words(self):
        passages = split_passages(words(500), size=200, overlap=40)
        self.assertTrue(all(len(passage.split()) <= 200 for passage in passages))

    def test_passages_overlap(self):
        passages = split_passages(words(10), size=4, overlap=1)
        self.assertEqual(passages, ["w0 w1 w2 w3", "w3 w4 w5 w6", "w6 w7 w8 w9"])

    def test_partial_final_passage_keeps_full_overlap(self):
        self.assertEqual(split_passages(words(6), size=5, overlap=3), [words(5), words(4, start=2)])

    def test_zero_overlap_keeps_words_in_order(self):
        self.assertEqual(split_passages("one\ttwo\nthree", size=2, overlap=0), ["one two", "three"])

    def test_all_words_are_in_the_passages(self):
        passages = split_passages(words(25), size=10, overlap=3)
        self.assertEqual(passages[-1].split()[-1], "w24")

    def test_empty_text_gives_no_passages(self):
        self.assertEqual(split_passages(""), [])
        self.assertEqual(split_passages("   \n\t "), [])

    def test_overlap_must_be_less_than_size(self):
        for overlap in (-1, 5, 6):
            with self.subTest(overlap=overlap), self.assertRaises(ValueError):
                split_passages("one two", size=5, overlap=overlap)


if __name__ == "__main__":
    unittest.main()
