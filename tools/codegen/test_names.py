import unittest

import names


class NamesTest(unittest.TestCase):
    def test_naming_json_examples(self):
        self.assertEqual(names.snake("licensePlate"), "license_plate")
        self.assertEqual(names.pascal("nfeKey"), "NfeKey")
        self.assertEqual(names.kebab("convertToMercosul"), "convert-to-mercosul")
        self.assertEqual(names.lower("licensePlate"), "licenseplate")
        self.assertEqual(names.snake("cid10"), "cid10")
        self.assertEqual(names.snake(names.strip_is("isValidMobile")), "valid_mobile")
        self.assertEqual(names.pascal("voterId"), "VoterId")
        self.assertEqual(names.camel("getInfo"), "getInfo")


if __name__ == "__main__":
    unittest.main()
