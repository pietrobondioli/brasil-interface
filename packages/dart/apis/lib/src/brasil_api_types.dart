/// The records of the BrasilAPI replies. `brasil_api.dart` exports them.
library;

/// A company in the CNPJ register (brasilApi.R4).
final class CnpjInfo {
  /// Creates a company.
  const new({
    required this.cnpj,
    required this.legalName,
    required this.tradeName,
    required this.status,
    required this.openedOn,
    required this.city,
    required this.uf,
    required this.zipCode,
  });

  /// The CNPJ, as the service gives it.
  final String cnpj;

  /// The legal name.
  final String legalName;

  /// The trade name, empty when the company has none.
  final String tradeName;

  /// The registration status, for example `ATIVA`.
  final String status;

  /// The ISO date the activity started, or null.
  final String? openedOn;

  /// The city.
  final String city;

  /// The UF (sigla).
  final String uf;

  /// The CEP, eight digits.
  final String zipCode;
}

/// A bank or payment institution (brasilApi.R5).
final class Bank {
  /// Creates a bank.
  const new({
    required this.ispb,
    required this.name,
    required this.code,
    required this.fullName,
  });

  /// The ISPB, eight digits.
  final String ispb;

  /// The short name.
  final String name;

  /// The COMPE code, or null for an institution that has none.
  final int? code;

  /// The full name.
  final String fullName;
}

/// The state and the cities of an area code (brasilApi.R7).
final class DddInfo {
  /// Creates the info of a DDD.
  const new({required this.state, required this.cities});

  /// The UF (sigla), for example `SP`.
  final String state;

  /// The city names, in the order of the reply.
  final List<String> cities;
}

/// A national holiday (brasilApi.R9).
final class Holiday {
  /// Creates a holiday.
  const new({required this.date, required this.name, required this.category});

  /// The ISO date.
  final String date;

  /// The name of the holiday.
  final String name;

  /// For example `national`.
  final String category;
}

/// A car brand of the FIPE table (brasilApi.R10).
final class FipeBrand {
  /// Creates a brand.
  const new({required this.code, required this.name});

  /// The FIPE brand code, as text.
  final String code;

  /// The name of the brand.
  final String name;
}

/// A book, by its ISBN-13 (brasilApi.R12).
final class IsbnBook {
  /// Creates a book.
  const new({
    required this.isbn,
    required this.title,
    required this.subtitle,
    required this.authors,
    required this.publisher,
    required this.year,
  });

  /// The ISBN-13, thirteen digits.
  final String isbn;

  /// The title.
  final String title;

  /// The subtitle, or null.
  final String? subtitle;

  /// The authors.
  final List<String> authors;

  /// The publisher, or null.
  final String? publisher;

  /// The year of publication, or null.
  final int? year;
}

/// An NCM code of the Mercosur nomenclature (brasilApi.R14).
final class NcmCode {
  /// Creates an NCM code.
  const new({
    required this.code,
    required this.description,
    required this.startDate,
    required this.endDate,
  });

  /// The eight digits, without the dots.
  final String code;

  /// The description, as the service sends it, with HTML markup when it has.
  final String description;

  /// The ISO date the code starts.
  final String startDate;

  /// The ISO date the code ends, `9999-12-31` when it has no end.
  final String endDate;
}

/// An institution that takes part in Pix (brasilApi.R15).
final class PixParticipant {
  /// Creates a participant.
  const new({
    required this.ispb,
    required this.name,
    required this.shortName,
    required this.modality,
    required this.participationType,
    required this.startedOn,
  });

  /// The ISPB, eight digits.
  final String ispb;

  /// The name.
  final String name;

  /// The short name.
  final String shortName;

  /// The modality of participation.
  final String modality;

  /// The type of participation.
  final String participationType;

  /// The ISO date the operation started, or null.
  final String? startedOn;
}

/// Whether a `.br` domain is free to register (brasilApi.R17). Not RDAP.
final class DomainAvailability {
  /// Creates an availability.
  const new({required this.domain, required this.available});

  /// The domain, in lower case.
  final String domain;

  /// True when the domain is free to register.
  final bool available;
}

/// A reference rate or index (brasilApi.R18).
final class Rate {
  /// Creates a rate.
  const new({required this.name, required this.value});

  /// The name of the rate.
  final String name;

  /// The rate as a decimal string, for example `13.75`.
  final String value;
}

/// One day of a CPTEC forecast (brasilApi.R20).
final class CptecDay {
  /// Creates a day.
  const new({
    required this.date,
    required this.condition,
    required this.min,
    required this.max,
  });

  /// The ISO date.
  final String date;

  /// The condition, in text.
  final String condition;

  /// The lowest temperature, or null.
  final int? min;

  /// The highest temperature, or null.
  final int? max;
}

/// The forecast of a city of CPTEC (brasilApi.R20).
final class CptecForecast {
  /// Creates a forecast.
  const new({
    required this.city,
    required this.state,
    required this.updatedOn,
    required this.days,
  });

  /// The city.
  final String city;

  /// The UF (sigla).
  final String state;

  /// The ISO date of the forecast.
  final String updatedOn;

  /// The days, in the order of the reply.
  final List<CptecDay> days;
}
