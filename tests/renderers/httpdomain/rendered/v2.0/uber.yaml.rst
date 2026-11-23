.. http:get:: /products

   **Product Types**

   .. openapi-commonmark:: "The Products endpoint returns information about the Uber products offered at a given location. The response includes the display name and other details about each product, and lists the products in the proper display order."


   :queryparam latitude:
      .. openapi-commonmark:: "Latitude component of location."

   :queryparamtype latitude: number:double, required
   :queryparam longitude:
      .. openapi-commonmark:: "Longitude component of location."

   :queryparamtype longitude: number:double, required
   :resjsonarr product_id:
      .. openapi-commonmark:: "Unique identifier representing a specific product for a given latitude & longitude. For example, uberX in San Francisco will have a different product_id than uberX in Los Angeles."

   :resjsonarrtype product_id: string
   :resjsonarr description:
      .. openapi-commonmark:: "Description of product."

   :resjsonarrtype description: string
   :resjsonarr display_name:
      .. openapi-commonmark:: "Display name of product."

   :resjsonarrtype display_name: string
   :resjsonarr capacity:
      .. openapi-commonmark:: "Capacity of product. For example, 4 people."

   :resjsonarrtype capacity: integer
   :resjsonarr image:
      .. openapi-commonmark:: "Image URL representing the product."

   :resjsonarrtype image: string

   :statuscode 200:
      .. openapi-commonmark:: "An array of products"


   :response default:
      .. openapi-commonmark:: "Unexpected error"


.. http:get:: /estimates/price

   **Price Estimates**

   .. openapi-commonmark:: "The Price Estimates endpoint returns an estimated price range for each product offered at a given location. The price estimate is provided as a formatted string with the full price range and the localized currency symbol.<br /><br />The response also includes low and high estimates, and the [ISO 4217](http://en.wikipedia.org/wiki/ISO_4217) currency code for situations requiring currency conversion. When surge is active for a particular product, its surge_multiplier will be greater than 1, but the price estimate already factors in this multiplier."


   :queryparam start_latitude:
      .. openapi-commonmark:: "Latitude component of start location."

   :queryparamtype start_latitude: number:double, required
   :queryparam start_longitude:
      .. openapi-commonmark:: "Longitude component of start location."

   :queryparamtype start_longitude: number:double, required
   :queryparam end_latitude:
      .. openapi-commonmark:: "Latitude component of end location."

   :queryparamtype end_latitude: number:double, required
   :queryparam end_longitude:
      .. openapi-commonmark:: "Longitude component of end location."

   :queryparamtype end_longitude: number:double, required
   :resjsonarr product_id:
      .. openapi-commonmark:: "Unique identifier representing a specific product for a given latitude & longitude. For example, uberX in San Francisco will have a different product_id than uberX in Los Angeles"

   :resjsonarrtype product_id: string
   :resjsonarr currency_code:
      .. openapi-commonmark:: "[ISO 4217](http://en.wikipedia.org/wiki/ISO_4217) currency code."

   :resjsonarrtype currency_code: string
   :resjsonarr display_name:
      .. openapi-commonmark:: "Display name of product."

   :resjsonarrtype display_name: string
   :resjsonarr estimate:
      .. openapi-commonmark:: "Formatted string of estimate in local currency of the start location. Estimate could be a range, a single number (flat rate) or \"Metered\" for TAXI."

   :resjsonarrtype estimate: string
   :resjsonarr low_estimate:
      .. openapi-commonmark:: "Lower bound of the estimated price."

   :resjsonarrtype low_estimate: number
   :resjsonarr high_estimate:
      .. openapi-commonmark:: "Upper bound of the estimated price."

   :resjsonarrtype high_estimate: number
   :resjsonarr surge_multiplier:
      .. openapi-commonmark:: "Expected surge multiplier. Surge is active if surge_multiplier is greater than 1. Price estimate already factors in the surge multiplier."

   :resjsonarrtype surge_multiplier: number

   :statuscode 200:
      .. openapi-commonmark:: "An array of price estimates by product"


   :response default:
      .. openapi-commonmark:: "Unexpected error"


.. http:get:: /estimates/time

   **Time Estimates**

   .. openapi-commonmark:: "The Time Estimates endpoint returns ETAs for all products offered at a given location, with the responses expressed as integers in seconds. We recommend that this endpoint be called every minute to provide the most accurate, up-to-date ETAs."


   :queryparam start_latitude:
      .. openapi-commonmark:: "Latitude component of start location."

   :queryparamtype start_latitude: number:double, required
   :queryparam start_longitude:
      .. openapi-commonmark:: "Longitude component of start location."

   :queryparamtype start_longitude: number:double, required
   :queryparam customer_uuid:
      .. openapi-commonmark:: "Unique customer identifier to be used for experience customization."

   :queryparamtype customer_uuid: string:uuid
   :queryparam product_id:
      .. openapi-commonmark:: "Unique identifier representing a specific product for a given latitude & longitude."

   :queryparamtype product_id: string
   :resjsonarr product_id:
      .. openapi-commonmark:: "Unique identifier representing a specific product for a given latitude & longitude. For example, uberX in San Francisco will have a different product_id than uberX in Los Angeles."

   :resjsonarrtype product_id: string
   :resjsonarr description:
      .. openapi-commonmark:: "Description of product."

   :resjsonarrtype description: string
   :resjsonarr display_name:
      .. openapi-commonmark:: "Display name of product."

   :resjsonarrtype display_name: string
   :resjsonarr capacity:
      .. openapi-commonmark:: "Capacity of product. For example, 4 people."

   :resjsonarrtype capacity: integer
   :resjsonarr image:
      .. openapi-commonmark:: "Image URL representing the product."

   :resjsonarrtype image: string

   :statuscode 200:
      .. openapi-commonmark:: "An array of products"


   :response default:
      .. openapi-commonmark:: "Unexpected error"


.. http:get:: /me

   **User Profile**

   .. openapi-commonmark:: "The User Profile endpoint returns information about the Uber user that has authorized with the application."


   :resjson first_name:
      .. openapi-commonmark:: "First name of the Uber user."

   :resjsonobj first_name: string
   :resjson last_name:
      .. openapi-commonmark:: "Last name of the Uber user."

   :resjsonobj last_name: string
   :resjson email:
      .. openapi-commonmark:: "Email address of the Uber user"

   :resjsonobj email: string
   :resjson picture:
      .. openapi-commonmark:: "Image URL of the Uber user."

   :resjsonobj picture: string
   :resjson promo_code:
      .. openapi-commonmark:: "Promo code of the Uber user."

   :resjsonobj promo_code: string

   :statuscode 200:
      .. openapi-commonmark:: "Profile information for a user"


   :response default:
      .. openapi-commonmark:: "Unexpected error"


.. http:get:: /history

   **User Activity**

   .. openapi-commonmark:: "The User Activity endpoint returns data about a user's lifetime activity with Uber. The response will include pickup locations and times, dropoff locations and times, the distance of past requests, and information about which products were requested.<br /><br />The history array in the response will have a maximum length based on the limit parameter. The response value count may exceed limit, therefore subsequent API requests may be necessary."


   :queryparam offset:
      .. openapi-commonmark:: "Offset the list of returned results by this amount. Default is zero."

   :queryparamtype offset: integer:int32
   :queryparam limit:
      .. openapi-commonmark:: "Number of items to retrieve. Default is 5, maximum is 100."

   :queryparamtype limit: integer:int32
   :resjson offset:
      .. openapi-commonmark:: "Position in pagination."

   :resjsonobj offset: integer:int32
   :resjson limit:
      .. openapi-commonmark:: "Number of items to retrieve (100 max)."

   :resjsonobj limit: integer:int32
   :resjson count:
      .. openapi-commonmark:: "Total number of items available."

   :resjsonobj count: integer:int32
   :resjson history[]:
   :resjsonobj history[]: object
   :resjson history[].uuid:
      .. openapi-commonmark:: "Unique identifier for the activity"

   :resjsonobj history[].uuid: string

   :statuscode 200:
      .. openapi-commonmark:: "History information for the given user"


   :response default:
      .. openapi-commonmark:: "Unexpected error"
