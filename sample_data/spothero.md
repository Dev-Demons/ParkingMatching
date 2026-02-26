🧠 So For SpotHero:
API Call:

GET or POST to transient?...

Response:

Clean JSON

Data Extraction:

Direct JSON parsing

Adapter Output Example:
{
  "provider": "spothero",
  "provider_location_id": "129512",
  "name": "Fairfield Inn New York JFK Airport - Uncovered Valet",
  "latitude": 40.666356,
  "longitude": -73.780119,
  "price_total": 394.53,
  "currency": "USD"
}
🏆 Important Architectural Insight

Now compare:

CheapAirportParking → HTML + embedded JSON
SpotHero → Direct JSON API

That proves why we needed to recon all providers first.

Your normalization layer must handle:

Different price formats (cents vs float)

Different location structures

Different ID types (string vs int)



{
    "tracking": {
        "action_id": "1d054ebd-b8cf-4e5c-97ed-f862ac001ef6",
        "search_id": "479f7fc5-9ea1-4dca-b575-81f9ea52d575"
    },
    "@next": "",
    "results": [
        {
            "distance": {
                "linear_meters": 2328.822909682585
            },
            "vehicle": null,
            "rates": [
                {
                    "quote": {
                        "meta": {
                            "quote_mac": "166672",
                            "quote_valid_until": "2026-03-11T15:00:00-04:00",
                            "partner_id": "",
                            "quote_token": ""
                        },
                        "total_price": {
                            "currency_code": "USD",
                            "value": 39453
                        },
                        "order": [
                            {
                                "meta": {},
                                "starts": "2026-02-25T14:00:00-05:00",
                                "ends": "2026-03-11T15:00:00-04:00",
                                "total_price": {
                                    "currency_code": "USD",
                                    "value": 39453
                                },
                                "facility_id": "129512",
                                "rate_id": "166672",
                                "items": [
                                    {
                                        "type": "rental",
                                        "short_description": "Subtotal",
                                        "full_description": "",
                                        "price": {
                                            "currency_code": "USD",
                                            "value": 33800
                                        }
                                    },
                                    {
                                        "type": "reservation_fee",
                                        "short_description": "Facility Fee",
                                        "full_description": "A fee determined by the garage operator to cover additional garage operator costs.",
                                        "price": {
                                            "currency_code": "USD",
                                            "value": 3508
                                        }
                                    },
                                    {
                                        "type": "blanket_fee",
                                        "short_description": "Service Fee",
                                        "full_description": "The service fee helps us cover the costs of running our platform and providing services related to your reservation. For more information, visit our FAQs.",
                                        "price": {
                                            "currency_code": "USD",
                                            "value": 2145
                                        }
                                    }
                                ]
                            }
                        ],
                        "items": [
                            {
                                "type": "rental",
                                "short_description": "Subtotal",
                                "full_description": "",
                                "price": {
                                    "currency_code": "USD",
                                    "value": 33800
                                }
                            },
                            {
                                "type": "reservation_fee",
                                "short_description": "Facility Fee",
                                "full_description": "A fee determined by the garage operator to cover additional garage operator costs.",
                                "price": {
                                    "currency_code": "USD",
                                    "value": 3508
                                }
                            },
                            {
                                "type": "blanket_fee",
                                "short_description": "Service Fee",
                                "full_description": "The service fee helps us cover the costs of running our platform and providing services related to your reservation. For more information, visit our FAQs.",
                                "price": {
                                    "currency_code": "USD",
                                    "value": 2145
                                }
                            }
                        ],
                        "advertised_price": {
                            "currency_code": "USD",
                            "value": 33800
                        }
                    },
                    "transient": {
                        "early_bird": null,
                        "rate_rule_title": "",
                        "rule_group_title": "Standard",
                        "rate_type": "matrix_flex_rates",
                        "redemption_type": "valet",
                        "parking_pass": {
                            "type": "valet",
                            "display_name": "Valet"
                        },
                        "amenities": [
                            {
                                "type": "valet",
                                "display_name": "Valet",
                                "description": "A valet will park the users vehicle at this facility."
                            },
                            {
                                "type": "paved",
                                "display_name": "Lot - Uncovered",
                                "description": "The surface of the facility is solid, such as asphalt or concrete."
                            },
                            {
                                "type": "attendant",
                                "display_name": "On-Site Staff",
                                "description": "The facility has staff on-site for assistance and questions."
                            },
                            {
                                "type": "shuttle",
                                "display_name": "Airport Shuttle",
                                "description": "The facility has a shuttle available to nearby destinations, like an airport."
                            }
                        ],
                        "cancellation_threshold_minutes": 0
                    }
                }
            ],
            "availability": {
                "unavailable_reasons": [],
                "available_spaces": 28,
                "available": true
            },
            "facility": {
                "transient": {
                    "redemption_instructions": {
                        "drive_up": [
                            {
                                "id": "128472",
                                "illustration": {
                                    "id": "2",
                                    "url": "https://res.cloudinary.com/spothero/image/upload/v1408636559/vvx8wv6aa4tcnhglhmry.png",
                                    "alt_text": "Valet Pass Show"
                                },
                                "text": "\u003cp\u003eShow the valet your SpotHero Parking Pass, either printed or on a mobile device.\u003c/p\u003e"
                            },
                            {
                                "id": "128473",
                                "illustration": {
                                    "id": "3",
                                    "url": "https://res.cloudinary.com/spothero/image/upload/v1408636496/qxzzfxbzzpv9uttohajw.png",
                                    "alt_text": "Valet Give Ticket"
                                },
                                "text": "\u003cp\u003eThe valet will hand you a ticket and will park your car. You must have this ticket in order to exit.\u003c/p\u003e"
                            },
                            {
                                "id": "128474",
                                "illustration": {
                                    "id": "88",
                                    "url": "https://res.cloudinary.com/spothero/image/upload/v1522772553/oyiwh1r0jt9tr8hugzc1.png",
                                    "alt_text": "Shuttle"
                                },
                                "text": "\u003cp\u003eFor the shuttle from the hotel to JFK airport, please reserve your seat for the time slot during check-in, as we have limited spaces per shuttle run.\u003c/p\u003e"
                            },
                            {
                                "id": "128476",
                                "illustration": {
                                    "id": "88",
                                    "url": "https://res.cloudinary.com/spothero/image/upload/v1522772553/oyiwh1r0jt9tr8hugzc1.png",
                                    "alt_text": "Shuttle"
                                },
                                "text": "\u003cp\u003eOnce you arrive at your terminal, please follow the signs to the AirTrain and take it to Federal Circle. Once you arrive at Federal Circle, please call the hotel at 718-977-3300 or use the courtesy phone for pick-up. Please allow 20\u0026ndash;30 minutes for the shuttle arrival due to the airport traffic and the airport renovation construction. \u0026nbsp;\u003c/p\u003e"
                            },
                            {
                                "id": "129340",
                                "illustration": {
                                    "id": "8",
                                    "url": "https://res.cloudinary.com/spothero/image/upload/v1408636065/hodnezajkpxuiisu0i4e.png",
                                    "alt_text": "See Ya (Wave)"
                                },
                                "text": "\u003cp\u003eSimply leave when you are ready to go!\u003c/p\u003e"
                            }
                        ]
                    },
                    "is_commuter_card_eligible": false
                },
                "common": {
                    "vehicle_policy": {
                        "oversize_vehicle_policy": null,
                        "dimension_restrictions": null
                    },
                    "clearance_inches": null,
                    "status": "on_sales_allowed",
                    "title": "Fairfield Inn New York JFK Airport - Uncovered Valet",
                    "slug": "156-08-rockaway-blvd-2",
                    "operator_display_name": "Jamaica Hotel Management Parking",
                    "id": "129512",
                    "parent_facility_id": "",
                    "description": "",
                    "barcode_type": "qrcode",
                    "facility_type": "valet_stand",
                    "navigation_tip": "From West and South We are just off the Belt Parkway, Exit 20 towards 150th street/Rockaway boulevard. Merge onto south conduit avenue and we will be on the corner of rockaway boulevard and south conduit. Make a right on 157th street and then make another right immediately to enter our Valet parking area. Please pull up to the back of the hotel where you will see the valet booth. Your car will be attended by our valet attendant. Please do not go to the front desk as they will not be able to assist you with your vehicle. From North to East We are just off the Belt Parkway/ Take Southern State Parkway (EAST) or Cross Island (SOUTH) to the belt parkway WEST. Then follow the signs to Belt Parkway / JFK Airport. Take exit 21A towards Rockaway Boulevard. At the first light make a left and we are located directly after the overpass on the right-hand side Make a right on 157th street and then make another right immediately to enter our Valet parking area. Please pull up to the back of the hotel where you will see the valet booth. Your car will be attended by our valet attendant. Please do not go to the front desk as they will not be able to assist you with your vehicle.",
                    "images": [
                        {
                            "id": "273214",
                            "url": "https://res.cloudinary.com/spothero/image/upload/w_4032,h_3024,q_50,x_2016,y_1512,c_fill,g_xy_center,f_auto/c_scale,fl_relative,g_south_east,l_logos:spothero,o_27,w_0.25,x_0.05,y_0.05/v1759758696/mdpav2ked5zfmrt1xoew.jpg",
                            "alt_text": ""
                        },
                        {
                            "id": "273216",
                            "url": "https://res.cloudinary.com/spothero/image/upload/w_4032,h_3024,q_50,x_2016,y_1512,c_fill,g_xy_center,f_auto/c_scale,fl_relative,g_south_east,l_logos:spothero,o_27,w_0.25,x_0.05,y_0.05/v1759758707/opfpajox1het26cxyo8b.jpg",
                            "alt_text": ""
                        },
                        {
                            "id": "273217",
                            "url": "https://res.cloudinary.com/spothero/image/upload/w_4032,h_3024,q_50,x_2016,y_1512,c_fill,g_xy_center,f_auto/c_scale,fl_relative,g_south_east,l_logos:spothero,o_27,w_0.25,x_0.05,y_0.05/v1759758709/axxsr2j0vpam1scdaibu.jpg",
                            "alt_text": ""
                        },
                        {
                            "id": "273215",
                            "url": "https://res.cloudinary.com/spothero/image/upload/w_4032,h_3024,q_50,x_2016,y_1512,c_fill,g_xy_center,f_auto/c_scale,fl_relative,g_south_east,l_logos:spothero,o_27,w_0.25,x_0.05,y_0.05/v1759758697/mkfrpryvrywwhk9vxpx5.jpg",
                            "alt_text": ""
                        },
                        {
                            "id": "273218",
                            "url": "https://res.cloudinary.com/spothero/image/upload/w_4032,h_3024,q_50,x_2016,y_1512,c_fill,g_xy_center,f_auto/c_scale,fl_relative,g_south_east,l_logos:spothero,o_27,w_0.25,x_0.05,y_0.05/v1759758717/ds4lnytx161vn5yiw22s.jpg",
                            "alt_text": ""
                        },
                        {
                            "id": "273219",
                            "url": "https://res.cloudinary.com/spothero/image/upload/w_4032,h_3024,q_50,x_2016,y_1512,c_fill,g_xy_center,f_auto/c_scale,fl_relative,g_south_east,l_logos:spothero,o_27,w_0.25,x_0.05,y_0.05/v1759758723/rczladvgwznxls6owyda.jpg",
                            "alt_text": ""
                        },
                        {
                            "id": "273220",
                            "url": "https://res.cloudinary.com/spothero/image/upload/w_4032,h_3024,q_50,x_2016,y_1512,c_fill,g_xy_center,f_auto/c_scale,fl_relative,g_south_east,l_logos:spothero,o_27,w_0.25,x_0.05,y_0.05/v1759758726/qnr02ratbi0jofv8kygt.jpg",
                            "alt_text": ""
                        }
                    ],
                    "supported_fee_types": [
                        "airport_tax",
                        "blanket_fee",
                        "facility_fee",
                        "monthly_fee"
                    ],
                    "parking_types": [],
                    "visual_flags": [],
                    "fees": [
                        {
                            "effective_start": "2025-11-01T08:00:00Z",
                            "effective_end": "",
                            "fee_type": "facility_fee",
                            "rate_type": "percent",
                            "amount": {
                                "currency_code": "USD",
                                "value": 0
                            },
                            "per_day": false
                        }
                    ],
                    "addresses": [
                        {
                            "id": "149053",
                            "city": "New York",
                            "state": "NY",
                            "street_address": "156-08 Rockaway Blvd",
                            "time_zone": "America/New_York",
                            "country": "US",
                            "postal_code": "11434",
                            "types": [
                                "physical"
                            ],
                            "latitude": 40.66635600000001,
                            "longitude": -73.78011999999998
                        },
                        {
                            "id": "149056",
                            "city": "Queens",
                            "state": "NY",
                            "street_address": "156-08 Rockaway Boulevard",
                            "time_zone": "America/New_York",
                            "country": "US",
                            "postal_code": "11434",
                            "types": [
                                "search",
                                "walking_distance",
                                "default_vehicle_entrance"
                            ],
                            "latitude": 40.666472000000006,
                            "longitude": -73.779838
                        }
                    ],
                    "restrictions": [
                        "Drop-Off to JFK Airport: Scheduled ONLY every HOUR on the HOUR by reservation ONLY. Guests will be dropped off directly at the departure terminal. For the shuttle from the hotel to JFK airport, please reserve your seat for the time slot during check-in, as we have limited spaces per shuttle run.",
                        "Due to size constraints, this location is unable to accommodate extended cab pickup trucks, large passenger vans, and large SUVs (Suburban, Escalade, etc).",
                        "JFK Airport Hotel Shuttle: Our complimentary shuttle schedule runs daily from 4:00 AM to 12:00 Midnight, providing transportation to and from JFK Airport ONLY.",
                        "Limited spaces available, and seats are not guaranteed on each shuttle run. If guests choose to take their own means of transportation to the airport, the hotel will not be responsible for payment or any lost luggage. We do not reserve spots prior to arrival for drop off from the HOTEL TO JFK AIRPORT.",
                        "Pick-Up from JFK Airport: Pick-up is available upon request from 4:00 AM – 12:00 Midnight at Federal Circle – Station C ONLY per NYC Port Authority regulations. Once you arrive at your terminal, please follow the signs to the AirTrain and take it to Federal Circle. Once you arrive at Federal Circle, please call the hotel at 718-977-3300 or use the courtesy phone for pick-up. Please allow 20–30 minutes for the shuttle arrival due to the airport traffic and the airport renovation construction.",
                        "Please ensure to go to the Back of the hotel and not the front desk. The front desk will NOT be able to assist you.",
                        "Please note a $10 oversized vehicle daily rate may be due at the site if applicable.",
                        "The hotel will not be responsible for any damages or theft of during your reservations."
                    ],
                    "alias_facility_ids": [],
                    "hours_of_operation": {
                        "periods": [],
                        "text": [
                            "This facility is open 24/7."
                        ],
                        "always_open": true
                    },
                    "cancellation": {
                        "allowed_by_customer": true,
                        "allowed_by_spothero_customer_service": true,
                        "minutes": 0
                    },
                    "rating": {
                        "average": 4.7,
                        "count": 32,
                        "one_star_count": 1,
                        "two_star_count": 0,
                        "three_star_count": 1,
                        "four_star_count": 3,
                        "five_star_count": 27
                    },
                    "inventory": {
                        "default_quantity": 65
                    },
                    "operator_id": 23980288,
                    "company_id": 25115,
                    "requirements": {
                        "printout": false,
                        "license_plate": true,
                        "phone_number": false
                    },
                    "oversize_fees_charged_onsite": false,
                    "allow_updating_reservation_after_entry": true,
                    "require_credit_card": true,
                    "is_scan_to_pay": false,
                    "is_part_of_loyalty_program": false,
                    "events": {
                        "allow_reservations_outside_hours_of_operations": false
                    },
                    "reservation_extension_enabled": true
                }
            },
            "options": {
                "commuter_card_eligible": false
            }
        }
    ],
    "display": {
        "map_radius": 2328.822909682585,
        "max_distance_meters": 2500
    }
}